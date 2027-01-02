# PB04 · Submit timesheet

Smart Time and Leave Assistance · MPMT-10 · Sprint 1 · High priority · Updated 2 January 2027

An employee checks the week and sends it to the manager. The week then shows **Pending review** and is locked. The manager sees it in the approval list. Approving or returning a week is [PB05](../PB05/README.md).

## Status

| Area | State |
| --- | --- |
| Backlog criteria | Both are built, see the table below |
| GitHub | Merged into `main` with pull request 6 on 18 December 2026 |
| Manual QA | **Nusaiba (QA)** manually tested all 15 [test cases](Test-Cases/QA-Test-Cases-PB-04-Submit-timesheet.xlsx) for this feature. See the [Sprint 1 manual results](../README.md#manual-qa). [Browser run evidence](Evidence/README.md). |
| Automated tests | See the [regression test report](../Sprint-1-Review/Regression-Test-Report.md) |
| Questions for the BA | Decided or accepted on 2 January 2027. A week can be sent before it ends, and the employee's current manager approves. See [Remaining BA decisions](../Sprint-1-Review/Remaining-BA-Decisions.md) |

## The backlog criteria in the code

| *Product Backlog.xlsx*, PB-04 | Where it is |
| --- | --- |
| Submitted timesheet shows "Pending review" and locks | `send_week` in `portal/submission.py`. Migrations 0007 and 0008 protect the sent week in the database |
| Manager sees it in their approval list | `visible_timesheets` in `portal/permissions.py` and the manager dashboard |

The reports and the evidence describe the version of 18 December 2026 with 314 tests.

[Final report](04-Testing/Corrections/Final-Verification-Report.md) · [Printable report](04-Testing/Corrections/Final-Verification-Report.pdf) · [Developer tests](04-Testing/Developer-Test-Report.md) · [QA instructions](04-Testing/QA-Handover/QA-README.md)

## Choose a starting point

| Reader | Read first | Supporting evidence |
| --- | --- | --- |
| Product owner | [Requirements](01-Requirements/Requirements.md) · [18 rules](01-Requirements/Business-Rules.md) · [Permissions](01-Requirements/Access-Rules.md) | [Acceptance criteria](04-Testing/QA-Handover/Acceptance-Criteria.md) · [Decisions still open](03-Development/Known-Limitations.md) |
| Code reviewer | [Overview](03-Development/Technical-Overview.md) · [Implementation](03-Development/Implementation-Notes.md) | [Logic](03-Development/Business-Logic.md) · [Validation](03-Development/Validation-and-Access-Rules.md) · [Traceability](01-Requirements/Requirements-Traceability.md) · [Excel](01-Requirements/Requirements-Traceability.xlsx) |
| Database reviewer | [Design](02-Design/Database-Design.md) · [Dictionary](03-Development/Data-Dictionary.md) | [Migrations](03-Development/Database-Changes.md) · [Migration results](04-Testing/Evidence/migration-verification.txt) |
| QA | [Setup](04-Testing/QA-Handover/Test-Environment-Setup.md) · [Test cases](Test-Cases/QA-Test-Cases-PB-04-Submit-timesheet.xlsx) · [Evidence](Evidence/README.md) | [Defect log](04-Testing/QA-Handover/Defect-Report-Template.xlsx) · [Sign-off](04-Testing/QA-Handover/QA-Sign-Off-Template.md) |
| Developer | Live demonstration | [Progress](03-Development/Development-Progress.md) · [Git history](03-Development/Git-Version-History.md) · [AI assistance](03-Development/AI-Use-Log.md) |
| Release reviewer | [Corrections](04-Testing/Corrections/Defect-Correction-Report.md) · [Register](04-Testing/Corrections/Updated-Defect-Register.xlsx) · [Regression](04-Testing/Corrections/Regression-Test-Report.md) | [Consistency review](04-Testing/Corrections/Documentation-Consistency-Report.md) · [PR and Jira drafts](04-Testing/Corrections/Delivery-Drafts.md) |

## Evidence key

T01–T52 refer to [Django methods](04-Testing/Evidence/submission-tests.txt). B01–B21 follow the workflow array in [Chrome results](04-Testing/Evidence/browser-verification.json). See [all 314 results](04-Testing/Evidence/automated-tests.txt), [command output](04-Testing/Evidence/command-results.txt), [fault replay](04-Testing/Evidence/defect-replay.txt) and [earlier layout measurements](04-Testing/Evidence/before-navigation.json). M01–M25 identify human cases in the [workbook of 18 December](https://github.com/smart-leave-time/New-Smart-Time/blob/5eebfa8c8d6f0cb1bbe3ed9019e9a38172f9890d/docs/PB04/04-Testing/Manual-Testing.xlsx). As an account name M01 is the demo manager.

The Evidence folder retains the three original pb04-* examples. The paired before-review and after-review images come from controlled runs with E01. Compare [375 px before](04-Testing/Evidence/before-review-375.png) and [after](04-Testing/Evidence/after-review-375.png). See [the pending week](04-Testing/Evidence/after-pending.png), [manager queue](04-Testing/Evidence/after-manager.png) and [rollback](04-Testing/Evidence/rollback.png). Browser automation does not establish human acceptance.

## Diagrams and printable material

| View | Edit | Read |
| --- | --- | --- |
| Use Case | – | [PNG](Diagrams/Sprint-1-UC-PB-04-Submit-timesheet.png) |
| Activity Diagram | – | [PNG](Diagrams/Sprint-1-AD-PB-04-Submit-timesheet-v2.png) |
| Sequence Diagram | – | [PNG](Diagrams/Sprint-1-SD-PB-04-Submit-timesheet-v2.png) |
| ER Diagram | [Draw.io](02-Design/ER-Diagram.drawio) | [PDF](02-Design/ER-Diagram.pdf) |
| UI Wireframes | [Draw.io](02-Design/UI-Wireframes.drawio) | [PDF](02-Design/UI-Wireframes.pdf) |

[Printable tests](04-Testing/Developer-Test-Report.pdf) · [Printable defect report](04-Testing/Corrections/Defect-Correction-Report.pdf) · [Printable migration notes](03-Development/Database-Changes.pdf) · [Printable business rules](01-Requirements/Business-Rules.pdf)

[MPMT-10](https://surge-global-team.atlassian.net/browse/MPMT-10) · Application commit `08a996e` · Branch `feature/pb04-timesheet-submission`.
