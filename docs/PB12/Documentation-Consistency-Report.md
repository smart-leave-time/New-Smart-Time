# Documentation consistency report

PB12 · Collect work activities and monitor project progress · Jira MPMT-57

For the whole team · v2.0 · 19 December 2026

> **No open contradiction was found.** The documents were compared with each other, with the code and with the test results. Each role still has to review its own documents.

## 1. How it was checked

| Method | What it compares |
| --- | --- |
| Package check by script | Links, requirement numbers, diagrams with their PDFs, sample rows, blank pages |
| Test mapping by script | Every PB12 test belongs to a test case, every requirement has a test case |
| Code excerpts by script | Study guide text and line numbers with the real files |
| Separate calculation | Figures in Sample-Data with the running portal |
| Reading | Workflow, rules, decisions and wording |

## 2. Results

| Check | Result |
| --- | --- |
| Links between documents | All work |
| Numbering | 17 FR, 6 NFR, 24 AC, 25 BR, 11 decisions and 34 test cases, none missing |
| Editable diagrams and PDFs | 5 of 5 equal, 13 sheets |
| Requirements with at least one test case | 23 of 23 |
| PB12 tests linked to a test case | 83 of 83 |
| Sample records | 46 in the workbook, in the calculation and in the portal |
| Code blocks in the study guide | 28 of 28 equal to the code |

## 3. The same facts everywhere

| Fact | Value | Where it appears |
| --- | --- | --- |
| Workflow | 16 steps. Steps 11 and 12 are independent | Requirements, activity diagram, study guide, final report |
| How collection starts | Schedule, command, button | Requirements, rules, use case, sequence diagrams, scheduling guide |
| Viewing a page | Never changes data | Rules, design, sequence diagram, test cases |
| Source of meetings and Jira work | PB02 tables only | Requirements, ER diagram, data dictionary, sample data |
| New tables and triggers | 2 tables, 6 triggers, 52 in total | Design, database design, ER diagram, implementation notes |
| First and second collection | 26 new, then 0 | Sample data, test cases, handover, test report |
| Tests | 346 existing, 83 new, 429 in total | Test reports, Definition of Done, final report |
| Browser results | 40 of 40 in Chrome | Test reports, handover, final report |
| D-04 | Waiting for the BA, not built | Requirements, risks, sprint review, handover |
| Manual QA | Not done | Checklist, execution report, handover, Definition of Done |

## 4. Corrected during development

| Found | Where | Correction |
| --- | --- | --- |
| Collection happened when a page was opened | First use case diagram | Schedule, command and button |
| Meetings and Jira work were copied | First design, ER diagram and sample data | Links to the PB02 records |
| 50 triggers expected | First design | 52 |
| 23 new records expected | First sample data | 26, because the 46 records are different |
| Three wrong line references | Study guide | Corrected and checked by script |
| Wrong name of one test | Activity collection logic | Corrected |
| 6 sets of figures instead of 7 | Developer test report | Corrected |
| Number of unconfirmed decisions | Requirements, status box | D-06 to D-11, and D-01 for its new file |

## 5. Differences from the source material

| Source | Difference | Reason |
| --- | --- | --- |
| Sprint 1 use case picture | It shows collection inside the page view | D-02 |
| UI mockup 9 | Approved hours, weekly chart, month filter and In review are missing | D-05 |
| Development brief | It suggests a status change for tasks | D-04 is not approved |

## 6. Documents by role

| Role | Documents | Review |
| --- | --- | --- |
| Business Analyst | Requirements, User-Stories-and-Acceptance-Criteria, Business-Rules, Access-Rules, Sample-Data, Use-Case, Activity-Diagram, Sequence-Diagram, UI-Wireframes | Open, Warun |
| Developer | Technical-Design, ER-Diagram, Architecture-and-Technology, Database-Design, Data-Dictionary, Activity-Collection-Logic, Progress-Calculation-Logic, Validation-and-Access-Rules, Implementation-Notes, Scheduling-Guide, Developer-Test-Report, Technical-Study-Guide, Demo-and-Viva-Guide, QA-Handover, AI-Use-Log, Git-Version-History | Open, Sanjay |
| QA | Test-Plan, Test-Cases, Requirements-Traceability-Matrix, Test-Execution-Report, Regression-Test-Report, Manual-Testing-Checklist, Defect-Register, Test-Evidence, QA-Sign-Off-Template | Open, Nusaiba |
| Scrum Master | Sprint-Backlog-Extract, Task-Breakdown, Definition-of-Ready, Definition-of-Done, Risk-and-Impediment-Register, Sprint-Review-Contribution, Retrospective-Contribution | Open, Miyashi |
| Team | README, Development-Progress, Documentation-Consistency-Report, Final-Verification-Report, Evidence | Open |

## 7. Not checked

- The `.drawio` files were not opened in draw.io.
- Nobody has compared the documents with a signed product backlog. The backlog workbook was used as the source.
- The review by each role has not taken place.
