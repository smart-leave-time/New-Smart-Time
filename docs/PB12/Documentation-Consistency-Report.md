# Documentation consistency report

PB12 · Collect work activities and monitor project progress · Jira MPMT-57

For the whole team · v2.3 · 19 December 2026

> **No open contradiction is known after the corrections.** Version 2.0 of this report said the same, and the independent review then found 29 wrong or too strong statements (D01 to D29). So this comparison can miss something. Each role still has to review its own documents.

## 1. How it was checked

| Method | What it compares |
| --- | --- |
| Package check by script | Links, requirement numbers, diagrams with their PDFs, sample rows, blank pages |
| Test mapping by script | Every PB12 test belongs to a test case, every requirement has a test case |
| Code excerpts by script | Study guide text and line numbers with the real files |
| Separate calculation | Figures in Sample-Data with the running portal |
| Reading | Workflow, rules, decisions and wording |
| Independent review by another AI tool | Documents, workbooks, diagrams and PDFs of commit `afc5be8` with the code and with real runs |

## 2. Results

| Check | Result |
| --- | --- |
| Links between documents | All work |
| Numbering | 17 FR, 6 NFR, 24 AC, 25 BR, 11 decisions and 34 test cases, none missing |
| Editable diagrams and PDFs | 5 of 5 equal, 13 sheets |
| Requirements with at least one test case | 23 of 23 |
| PB12 tests linked to a test case | 113 of 113 |
| Sample records | 46 in the workbook, in the calculation and in the portal |
| Code blocks in the study guide | 30 of 30 equal to the code |

## 3. The same facts everywhere

| Fact | Value | Where it appears |
| --- | --- | --- |
| Workflow | 16 steps. Steps 11 and 12 are independent | Requirements, activity diagram, study guide, final report |
| How collection starts | Schedule, command, button | Requirements, rules, use case, sequence diagrams, scheduling guide |
| Viewing a page | Never changes business data | Rules, design, sequence diagram, test cases |
| Matching | By project ID and exact employee ID, never by name | Requirements, rules, logic, design, study guide, test cases |
| Source of meetings and Jira work | PB02 tables only | Requirements, ER diagram, data dictionary, sample data |
| New tables and triggers | 2 tables and 10 triggers in migrations 0011 to 0013, 56 triggers in total | Design, database design, ER diagram, implementation notes |
| First and second collection | 26 new, then 0 | Sample data, test cases, handover, test report |
| Tests | 346 existing, 113 new for PB12, 3 for PB11, 462 in total | Test reports, Definition of Done, final report |
| Browser results | 40 of 40 in Chrome | Test reports, handover, final report |
| D-04 | Waiting for the BA, not built | Requirements, risks, sprint review, handover |
| Independent review | Done on the first version. Corrections not reviewed | README, handover, Definition of Done, final report |
| Test counts | Whole numbers from 0 to 1,000,000 | Requirements, rules, data dictionary, validation rules |
| Sample loader | Fills an ID only if ID and name belong together | Database design, logic, data dictionary, README |
| Findings of the independent review | 10 corrected, 3 limitations (F05, F07, F12) | README, notes, handover, final report |
| Points of the re-check | N01 and N02 are limitations, N03 is corrected | README, notes, database design, validation rules, final report |
| Load Jira tasks (PB11) | By name, but never with the ID of another project | Notes, handover, regression report, final report |
| Manual QA | Not done | Checklist, execution report, handover, Definition of Done |

## 4. Corrected during development

| Found | Where | Correction |
| --- | --- | --- |
| Collection happened when a page was opened | First use case diagram | Schedule, command and button |
| Meetings and Jira work were copied | First design, ER diagram and sample data | Links to the PB02 records |
| 50 triggers expected | First design | 52, then 53 and 56 after the review |
| 23 new records expected | First sample data | 26, because the 46 records are different |
| Three wrong line references | Study guide | Corrected and checked by script |
| Wrong name of one test | Activity collection logic | Corrected |
| 6 sets of figures instead of 7 | Developer test report | Corrected |
| Number of unconfirmed decisions | Requirements, status box | D-06 to D-11, and D-01 for its new file |
| Protection by the database described without exceptions | Requirements, rules, database design, validation rules, final report | The known limitations N01 and N02 are named |

## 5. Corrected after the independent review

| Point | What was wrong | Correction |
| --- | --- | --- |
| D01 to D03 | Correct matching, privacy between projects and equal values were promised without limits | Code corrected (F01 to F04, F08). Confirmed hours can differ after a later correction, and the documents say so |
| D04 | Every failed run was promised in the history | The exception with a locked database is named (F07) |
| D05 | The database was said to refuse every wrong value | Trigger added (F03). Text length and whole numbers were first named as a limit, then checked by migration 0013 (F11) |
| D06, D07, D10 | Safe handling of bad records, finished meetings and ownership were only partly true | Code corrected (F06, F08, F09) |
| D08 | The steady number of queries was promised in general | It applies to the progress page only |
| D09 | "Viewing never changes data" | Business data. The session is named (F05) |
| D11 | 23 PB02 records linked | 16 linked and 10 saved from the file, 26 together |
| D12 | The 92% example needed only a test runner | E02 must also be an active team member |
| D13 | The handover started with a collection, before M03 and M25 | M03, M25, then M04. How to reset is explained |
| D14 | The quick start had no demo data and no passwords | Both load commands and `changepassword` added |
| D15 | The expected counts had no end date | Valid until 15 January 2030 |
| D16 | M07 expected a new visible time at once | Wait one minute first |
| D17 | M26 used a staff account that cannot open the lists | `createsuperuser` added |
| D18, D26 | Index count, constraints and trigger messages | Explained exactly |
| D19, D20 | When completion changes, and what renaming an environment causes | Corrected |
| D21, D23 | Number of participants, and counting meetings by ID only | Two in the tests, three in the browser. Counted by ID and date |
| D22 | "Not available" without any test run | "No test runs yet" |
| D24, D25 | Order of access checks, content of the page, purpose of one test | Corrected |
| D27, D28 | Overlapping runs with different projects, other tool types | Corrected |
| D29 | "No key is in a commit" | The older development key in `config/settings.py` is named |

## 6. Differences from the source material

| Source | Difference | Reason |
| --- | --- | --- |
| Sprint 1 use case picture | It shows collection inside the page view | D-02 |
| UI mockup 9 | Approved hours, weekly chart, month filter and In review are missing | D-05 |
| Development brief | It suggests a status change for tasks | D-04 is not approved |

## 7. Documents by role

| Role | Documents | Review |
| --- | --- | --- |
| Business Analyst | Requirements, User-Stories-and-Acceptance-Criteria, Business-Rules, Access-Rules, Sample-Data, Use-Case, Activity-Diagram, Sequence-Diagram, UI-Wireframes | Open, Warun |
| Developer | Technical-Design, ER-Diagram, Architecture-and-Technology, Database-Design, Data-Dictionary, Activity-Collection-Logic, Progress-Calculation-Logic, Validation-and-Access-Rules, Implementation-Notes, Scheduling-Guide, Developer-Test-Report, Technical-Study-Guide, Demo-and-Viva-Guide, QA-Handover, AI-Use-Log, Git-Version-History | Open, Sanjay |
| QA | Test-Plan, Test-Cases, Requirements-Traceability-Matrix, Test-Execution-Report, Regression-Test-Report, Manual-Testing-Checklist, Defect-Register, Test-Evidence, QA-Sign-Off-Template | Open, Nusaiba |
| Scrum Master | Sprint-Backlog-Extract, Task-Breakdown, Definition-of-Ready, Definition-of-Done, Risk-and-Impediment-Register, Sprint-Review-Contribution, Retrospective-Contribution | Open, Miyashi |
| Team | README, Development-Progress, Documentation-Consistency-Report, Final-Verification-Report, Evidence | Open |

## 8. Not checked

- The corrected documents have not been reviewed independently.
- The `.drawio` files were not opened in draw.io.
- Nobody has compared the documents with a signed product backlog. The backlog workbook was used as the source.
- The review by each role has not taken place.
