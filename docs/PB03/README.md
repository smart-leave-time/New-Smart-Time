# PB-03 · Employee timesheet decisions

[All backlogs](../README.md) · [Two-page revision PDF](Study-Materials/00-Start-Here.pdf) · [Study pack ZIP](PB03-Study-Materials.zip)

PB-02 suggests work. PB-03 lets an employee confirm, correct or reject a suggestion and add missing work to their own draft. Independent testing, formal acceptance and release are pending.

## Studying for the viva

1. Read the [final study guide](Study-Materials/Stage-07-Final-Study-Guide.pdf) for the complete workflow.
2. Try the [demo](Developer-Documents/Demo-and-Viva-Guide.md) on paper. Explain why Ravi sees **4.25 hours** for the week and **12.25 hours** on the dashboard.
3. Check the [calculation](Developer-Documents/Recorded-Hours-Calculation.md). Use the [reading order](Study-Materials/README.md) to open each stage as a PDF or searchable Markdown.

## Find a document

| Folder | What to open |
| --- | --- |
| [Study materials](Study-Materials/) | [Reading order and practice questions](Study-Materials/README.md) · [Markdown guides](Study-Materials/Markdown/) |
| [Planning](Planning/) | [Requirements](Requirements.md) · [BA proposals](Planning/BA/01-Requirements-and-Rules.md) · [Sample data](Planning/BA/02-Sample-Data.md) · [Wireframe](Planning/BA/03-Wireframe.md) · [Diagrams](Planning/BA/04-Diagrams.md) · [Sprint tracker](Planning/Scrum-Master/01-Sprint-Tracker.md) |
| [Developer documents](Developer-Documents/) | [Technical overview](Developer-Documents/Technical-Overview.md) · [Database design](Developer-Documents/Database-Design.md) · [Business logic](Developer-Documents/Business-Logic.md) · [Known limitations](Developer-Documents/Known-Limitations.md) |
| [QA handover](QA-Handover/) | [QA instructions](QA-Handover/QA-README.md) · [Acceptance criteria](QA-Handover/Acceptance-Criteria.md) · [Scenarios](QA-Handover/Test-Scenarios.xlsx) · [Expected results](QA-Handover/Expected-Results.xlsx) |
| [Reports](Reports/) | [Completion report](Reports/Completion-Report.md) · [Progress by stage](Reports/Development-Progress.md) · [Developer tests](Reports/Stage-06-Developer-Test-Report.md) · [Manual testing workbook](Reports/Stage-06-Manual-Testing.xlsx) · [Screenshots](Reports/Evidence/) |
| [Archive](Archive/) | [Early analysis](Archive/Stage-01-Technical-Analysis.md) · [Original plan](Archive/Stage-01-Implementation-Plan.md) · [Database report](Archive/Stage-02-Database-Report.md) · Original [developer](Archive/Developer/) and [QA](Archive/QA/) templates |

The two team packages are in [Reports/Handovers](Reports/Handovers/). Download the [developer ZIP](Reports/Handovers/PB03-Developer-Documents.zip) or the [QA ZIP](Reports/Handovers/PB03-QA-Handover.zip).

## Original sprint responsibilities

Use the [completion report](Reports/Completion-Report.md) to check what was implemented. The table below records the original plan for Sprint 1.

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
