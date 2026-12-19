# Documentation consistency report

PB12 · Collect work activities and monitor project progress · Jira MPMT-57

For the whole team · v2.6 · 19 December 2026

> *Product Backlog.xlsx*, Product backlog D8, supplies the three PB12 criteria. The earlier repository wording omitted the Delayed label. The project-level interpretation is pending BA review (D-12).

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
| Links | Checked local Markdown targets in PB12 |
| Numbering | 17 FR, 6 NFR, 25 scenarios, 26 BR, 12 decisions and 34 test cases, none missing |
| Diagrams | Five diagrams, 13 sheets. Updated the use case, activity, sequence and wireframe examples for the Delayed label. No schema change. Checked XML and PDF sheet counts. No draw.io editor test |
| Requirements with at least one test case | 23 of 23 |
| PB12 tests linked to a test case | 125 methods mapped in Test-Cases.xlsx, plus the 5 PB11 tests |
| Sample records | 46 in the workbook, in the calculation and in the portal |
| Source excerpts | Every numbered example in the study guide was compared by script with the code of commit `4a88bdb` |

## 3. The same facts everywhere

| Fact | Value | Where it appears |
| --- | --- | --- |
| Workflow | 16 steps. Steps 11 and 12 are independent | Requirements, activity diagram, study guide, final report |
| How collection starts | Schedule, command, button | Requirements, rules, use case, sequence diagrams, scheduling guide |
| Viewing a page | Never changes business data | Rules, design, sequence diagram, test cases |
| Matching | By project ID and exact employee ID, never by name | Requirements, rules, logic, design, study guide, test cases |
| Source of meetings and Jira work | PB02 tables only | Requirements, ER diagram, data dictionary, sample data |
| Storage | Two PB12 tables and 13 PB12 triggers. 59 triggers in total through 0014 | Design, implementation notes and database report |
| First and second collection | 26 new, then 0 | Sample data, test cases, handover, test report |
| Tests | 346 earlier, 125 PB12, 5 PB11 isolation. 476 total | Reports, Definition of Done |
| Deliberate faults | First set 42 of 42, second set 45 of 52 | Test reports, handover, notes |
| Browser | Chrome for the last corrections. Chrome workflow and Edge states for the version before. Earlier 40 Chrome checks retained as historical evidence | Test reports and final report |
| D-04 | Waiting for the BA, not built | Requirements, risks, sprint review, handover |
| D-12 | Show Delayed after the project end date until Completed, in the project list, on the project page and on the progress page. The BA must confirm this reading of AC03 | FR-07, BR-26, AC-25, TC-12, M02 |
| Independent review | Only the first version was reviewed independently. Open for the current version | README, handover, Definition of Done, final report |
| Test counts | Whole numbers from 0 to 1,000,000 | Requirements, rules, data dictionary, validation rules |
| Sample loader | Requires matching ID, name and unchanged source fields | Database design, logic, data dictionary, README |
| Review | F05 concerns session cleanup. F07 can leave a log only. F12 corrected | Notes and final report |
| Protection of history | 0014 blocks `INSERT OR REPLACE` and the values of N02. R04 and R05 remain possible with commands typed directly into the database file | Rules, requirements, database design, notes, final report |
| Real database | At 0014, 23 project IDs added after a backup, nothing collected | README, progress, Git history, database design, final report |
| Load Jira tasks (PB11) | Name plus ownership checks, including for legacy rows | Notes, handover, regression report, final report |
| Manual QA | Not done | Checklist, execution report, handover, Definition of Done |

## 4. Corrected during development

| Found | Where | Correction |
| --- | --- | --- |
| Collection happened when a page was opened | First use case diagram | Schedule, command and button |
| Meetings and Jira work were copied | First design, ER diagram and sample data | Links to the PB02 records |
| 50 triggers expected | First design | 52, then 53, 56 and 59 through 0014 |
| 23 new records expected | First sample data | 26, because the 46 records are different |
| Three wrong line references | Study guide | Corrected and checked by script |
| Wrong name of one test | Activity collection logic | Corrected |
| 6 sets of figures instead of 7 | Developer test report | Corrected |
| Number of unconfirmed decisions | Requirements, status box | D-06 to D-12, and D-01 for its new file |
| Integrity claims | Requirements, rules, database design and validation | 0014 guards the reported writes. The remaining gaps are named in section 6 |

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

## 6. Corrected after the review of commit `fcc0d4e`

| Point | What was wrong | Correction |
| --- | --- | --- |
| R04 | Several documents said that linked records cannot be replaced | Only `INSERT OR REPLACE` is blocked. `UPDATE OR REPLACE` is a known limitation |
| R05 | Completed projects and their activity were called read-only without exception | True for the portal. `INSERT OR REPLACE` on the project table is a known limitation |
| R10 | "42 of 42 faults noticed" sounded like a complete check | Both sets are named: 42 of 42 and 45 of 52 |
| R11 | "Nobody can test which project IDs exist" | The New project form says that an ID is already in use |
| R12 | Documents still said: not pushed, database at 0011, final patch not committed, two new tests | Branch, commits, database and test numbers are up to date |
| BR-10 | One bad record never stops the others, but a bad project name did (R06) | The code now follows the rule, and the documents name the case |

Older runs keep their own numbers, because they describe what was true then.

## 7. Differences from the source material

| Source | Difference | Reason |
| --- | --- | --- |
| Sprint 1 use case picture | It shows collection inside the page view | D-02 |
| UI mockup 9 | Approved hours, weekly chart, month filter and In review are missing | D-05 |
| Development brief | It suggests a status change for tasks | D-04 is not approved |

## 8. Documents by role

| Role | Documents | Review |
| --- | --- | --- |
| Business Analyst | Requirements, User-Stories-and-Acceptance-Criteria, Business-Rules, Access-Rules, Sample-Data, Use-Case, Activity-Diagram, Sequence-Diagram, UI-Wireframes | Open, Warun |
| Developer | Technical-Design, ER-Diagram, Architecture-and-Technology, Database-Design, Data-Dictionary, Activity-Collection-Logic, Progress-Calculation-Logic, Validation-and-Access-Rules, Implementation-Notes, Scheduling-Guide, Developer-Test-Report, Technical-Study-Guide, Demo-and-Viva-Guide, QA-Handover, AI-Use-Log, Git-Version-History | Open, Sanjay |
| QA | Test-Plan, Test-Cases, Requirements-Traceability-Matrix, Test-Execution-Report, Regression-Test-Report, Manual-Testing-Checklist, Defect-Register, Test-Evidence, QA-Sign-Off-Template | Open, Nusaiba |
| Scrum Master | Sprint-Backlog-Extract, Task-Breakdown, Definition-of-Ready, Definition-of-Done, Risk-and-Impediment-Register, Sprint-Review-Contribution, Retrospective-Contribution | Open, Miyashi |
| Team | README, Development-Progress, Documentation-Consistency-Report, Final-Verification-Report, Evidence | Open |

## 9. Not checked

- The corrected documents have not been reviewed independently.
- The `.drawio` files were not opened in draw.io.
- A signed backlog and the exact v4 workbook were unavailable.
- The review by each role has not taken place.
