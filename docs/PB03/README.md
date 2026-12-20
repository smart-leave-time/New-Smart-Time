# PB-03 · Employee timesheet decisions

[All backlogs](../README.md) · [Two-page revision PDF](05-Study-Materials/00-Start-Here.pdf) · [Study pack ZIP](05-Study-Materials/PB03-Study-Materials.zip)

PB-02 suggests work. PB-03 lets an employee confirm, correct or reject a suggestion and add missing work to their own draft. Independent testing, formal acceptance and release are pending.

## Studying for the viva

1. Read the [final study guide](05-Study-Materials/Stage-07-Final-Study-Guide.pdf) for the complete workflow.
2. Try the [demo](05-Study-Materials/Demo-and-Viva-Guide.md) on paper. Explain why Ravi sees **4.25 hours** for the week and **12.25 hours** on the dashboard.
3. Check the [calculation](03-Development/Recorded-Hours-Calculation.md). Use the [reading order](05-Study-Materials/README.md) to open each stage as a PDF or searchable Markdown.

## Find a document

| Folder | What to open |
| --- | --- |
| [Study materials](05-Study-Materials) | [Reading order and practice questions](05-Study-Materials/README.md) · [Markdown guides](05-Study-Materials/Markdown) |
| [Planning](.) | [Requirements](01-Requirements/Requirements.md) · [BA proposals](01-Requirements/BA/01-Requirements-and-Rules.md) · [Sample data](01-Requirements/BA/02-Sample-Data.md) · [Wireframe](02-Design/BA/03-Wireframe.md) · [Diagrams](02-Design/BA/04-Diagrams.md) · [Sprint tracker](01-Requirements/Scrum-Master/01-Sprint-Tracker.md) |
| [Developer documents](.) | [Technical overview](03-Development/Technical-Overview.md) · [Database design](02-Design/Database-Design.md) · [Business logic](03-Development/Business-Logic.md) · [Known limitations](03-Development/Known-Limitations.md) |
| [QA handover](04-Testing/QA-Handover) | [QA instructions](04-Testing/QA-Handover/QA-README.md) · [Acceptance criteria](04-Testing/QA-Handover/Acceptance-Criteria.md) · [Scenarios](04-Testing/QA-Handover/Test-Scenarios.xlsx) · [Expected results](04-Testing/QA-Handover/Expected-Results.xlsx) |
| [Reports](04-Testing/Reports) | [Completion report](04-Testing/Reports/Completion-Report.md) · [Progress by stage](04-Testing/Reports/Development-Progress.md) · [Developer tests](04-Testing/Reports/Stage-06-Developer-Test-Report.md) · [Manual testing workbook](04-Testing/Reports/Stage-06-Manual-Testing.xlsx) · [Screenshots](04-Testing/Reports/Evidence) |
| [Archive](../audits/PB03/Archive) | [Early analysis](../audits/PB03/Archive/Stage-01-Technical-Analysis.md) · [Original plan](../audits/PB03/Archive/Stage-01-Implementation-Plan.md) · [Database report](../audits/PB03/Archive/Stage-02-Database-Report.md) · Original [developer](../audits/PB03/Archive/Developer) and [QA](../audits/PB03/Archive/QA) templates |

The two team packages are in [Reports/Handovers](04-Testing/Reports/Handovers). Download the [developer ZIP](04-Testing/Reports/Handovers/PB03-Developer-Documents.zip) or the [QA ZIP](04-Testing/Reports/Handovers/PB03-QA-Handover.zip).

## Original sprint responsibilities

Use the [completion report](04-Testing/Reports/Completion-Report.md) to check what was implemented. The table below records the original plan for Sprint 1.

| Stage | Lead | Work and evidence |
|---|---|---|
| 01 · Agree on scope | Warun | Review the rules, examples and diagrams. Record decisions D1–D5. Nusaiba reviews testability. |
| 02 · Prepare data storage | Sanjay | Inspect PB-01 and PB-02 models. Document fields, relationships and any migration. Check old records before and after. |
| 03 · Process suggestions | Sanjay | Implement and test confirm, edit and reject for the employee’s own draft. |
| 04 · Add work and calculate totals | Sanjay | Save manual entries, validate hours and verify recorded totals against the worked example. |
| 05 · Build the employee screen | Sanjay | Connect actions to My Timesheet. Show errors, decisions and updated totals on desktop and mobile. |
| 06 · Verify the feature | Sanjay and Nusaiba | Run developer checks, share the tested commit, then run independent QA. Record defects and retests separately. |
| 07 · Release and demonstrate | Miyashi and team | Review QA outcome, link the pull request, merge when accepted, verify main and update Jira. |

Share the same version of the BA rules and examples with the developer and QA teams. GitHub can display the Mermaid diagrams in the Markdown files.

**Scope boundary** — Manager approval belongs to PB-04. Reporting belongs to PB-05. Submission is a separate decision in D5.
