# PB04 · Submit and lock a weekly timesheet

**PB04 · MPMT-10** · 18 December 2026 · Developer verification · QA pending

**Ready for independent review and human testing.** The local candidate passed 314 automated tests. E01 sent 4.25 hours. M01 gained one pending row. Manual results and signatures are open. Publication awaits the owner.

[Final report](04-Testing/Corrections/Final-Verification-Report.md) · [Printable report](04-Testing/Corrections/Final-Verification-Report.pdf) · [Developer tests](04-Testing/Developer-Test-Report.md) · [QA instructions](04-Testing/QA-Handover/QA-README.md) · [Study guide](05-Study-Materials/PB04-Study-Guide.pdf)

## Choose a starting point

| Reader | Read first | Supporting evidence |
| --- | --- | --- |
| Product owner | [Requirements](01-Requirements/Requirements.md) · [18 rules](01-Requirements/Business-Rules.md) · [Permissions](01-Requirements/Access-Rules.md) | [Acceptance criteria](04-Testing/QA-Handover/Acceptance-Criteria.md) · [Decisions still open](03-Development/Known-Limitations.md) |
| Code reviewer | [Overview](03-Development/Technical-Overview.md) · [Implementation](03-Development/Implementation-Notes.md) | [Logic](03-Development/Business-Logic.md) · [Validation](03-Development/Validation-and-Access-Rules.md) · [Traceability](01-Requirements/Requirements-Traceability.md) · [Excel](01-Requirements/Requirements-Traceability.xlsx) |
| Database reviewer | [Design](02-Design/Database-Design.md) · [Dictionary](03-Development/Data-Dictionary.md) | [Migrations](03-Development/Database-Changes.md) · [Migration results](04-Testing/Evidence/migration-verification.txt) |
| QA | [Setup](04-Testing/QA-Handover/Test-Environment-Setup.md) · [25 manual cases](04-Testing/Manual-Testing.xlsx) · [Scenarios](04-Testing/QA-Handover/Test-Scenarios.xlsx) | [Defect log](04-Testing/QA-Handover/Defect-Report-Template.xlsx) · [Sign-off](04-Testing/QA-Handover/QA-Sign-Off-Template.md) |
| Developer | [Study guide source](05-Study-Materials/PB04-Study-Guide.md) · [Live demonstration](05-Study-Materials/Demo-and-Viva-Guide.md) | [Progress](03-Development/Development-Progress.md) · [Git history](03-Development/Git-Version-History.md) · [AI assistance](03-Development/AI-Use-Log.md) |
| Release reviewer | [Corrections](04-Testing/Corrections/Defect-Correction-Report.md) · [Register](04-Testing/Corrections/Updated-Defect-Register.xlsx) · [Regression](04-Testing/Corrections/Regression-Test-Report.md) | [Consistency review](04-Testing/Corrections/Documentation-Consistency-Report.md) · [PR and Jira drafts](04-Testing/Corrections/Delivery-Drafts.md) |

## Evidence key

T01–T52 refer to [Django methods](04-Testing/Evidence/submission-tests.txt). B01–B21 follow the workflow array in [Chrome results](04-Testing/Evidence/browser-verification.json). See [all 314 results](04-Testing/Evidence/automated-tests.txt), [command output](04-Testing/Evidence/command-results.txt), [fault replay](04-Testing/Evidence/defect-replay.txt) and [earlier layout measurements](04-Testing/Evidence/before-navigation.json). M01–M25 identify human cases in the workbook. As an account name M01 is the demo manager.

The Evidence folder retains the three original pb04-* examples. The paired before-review and after-review images come from controlled runs with E01. Compare [375 px before](04-Testing/Evidence/before-review-375.png) and [after](04-Testing/Evidence/after-review-375.png). See [the pending week](04-Testing/Evidence/after-pending.png), [manager queue](04-Testing/Evidence/after-manager.png) and [rollback](04-Testing/Evidence/rollback.png). Browser automation does not establish human acceptance.

## Diagrams and printable material

| View | Edit | Read |
| --- | --- | --- |
| Use Case | [Draw.io](02-Design/Use-Case.drawio) | [PDF](02-Design/Use-Case.pdf) |
| Activity Diagram | [Draw.io](02-Design/Activity-Diagram.drawio) | [PDF](02-Design/Activity-Diagram.pdf) |
| Sequence Diagram | [Draw.io](02-Design/Sequence-Diagram.drawio) | [PDF](02-Design/Sequence-Diagram.pdf) |
| ER Diagram | [Draw.io](02-Design/ER-Diagram.drawio) | [PDF](02-Design/ER-Diagram.pdf) |
| UI Wireframes | [Draw.io](02-Design/UI-Wireframes.drawio) | [PDF](02-Design/UI-Wireframes.pdf) |

[Printable tests](04-Testing/Developer-Test-Report.pdf) · [Printable defect report](04-Testing/Corrections/Defect-Correction-Report.pdf) · [Printable migration notes](03-Development/Database-Changes.pdf) · [Printable business rules](01-Requirements/Business-Rules.pdf)

[MPMT-10](https://surge-global-team.atlassian.net/browse/MPMT-10) · Application commit `08a996e` · Branch `feature/pb04-timesheet-submission`. Identify the handover commit with `git log -1 -- docs/PB04`.
