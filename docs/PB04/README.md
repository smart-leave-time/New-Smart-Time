# PB04 · Submit and lock a weekly timesheet

**PB04 · MPMT-10** · 18 December 2026 · Developer verification · QA pending

**Ready for independent review and human testing.** The local candidate passed 314 automated tests. E01 sent 4.25 hours. M01 gained one pending row. Manual results and signatures are open. Publication awaits the owner.

[Final report](Corrections/Final-Verification-Report.md) · [Printable report](Corrections/Final-Verification-Report.pdf) · [Developer tests](Developer-Test-Report.md) · [QA instructions](QA-Handover/QA-README.md) · [Study guide](PB04-Study-Guide.pdf)

## Choose a starting point

| Reader | Read first | Supporting evidence |
| --- | --- | --- |
| Product owner | [Requirements](Requirements.md) · [18 rules](Business-Rules.md) · [Permissions](Access-Rules.md) | [Acceptance criteria](QA-Handover/Acceptance-Criteria.md) · [Decisions still open](Developer-Documents/Known-Limitations.md) |
| Code reviewer | [Overview](Developer-Documents/Technical-Overview.md) · [Implementation](Developer-Documents/Implementation-Notes.md) | [Logic](Developer-Documents/Business-Logic.md) · [Validation](Developer-Documents/Validation-and-Access-Rules.md) · [Traceability](Developer-Documents/Requirements-Traceability.md) · [Excel](Developer-Documents/Requirements-Traceability.xlsx) |
| Database reviewer | [Design](Developer-Documents/Database-Design.md) · [Dictionary](Developer-Documents/Data-Dictionary.md) | [Migrations](Developer-Documents/Database-Changes.md) · [Migration results](Evidence/migration-verification.txt) |
| QA | [Setup](QA-Handover/Test-Environment-Setup.md) · [25 manual cases](Manual-Testing.xlsx) · [Scenarios](QA-Handover/Test-Scenarios.xlsx) | [Defect log](QA-Handover/Defect-Report-Template.xlsx) · [Sign-off](QA-Handover/QA-Sign-Off-Template.md) |
| Developer | [Study guide source](PB04-Study-Guide.md) · [Live demonstration](Developer-Documents/Demo-and-Viva-Guide.md) | [Progress](Development-Progress.md) · [Git history](Developer-Documents/Git-Version-History.md) · [AI assistance](Developer-Documents/AI-Use-Log.md) |
| Release reviewer | [Corrections](Corrections/Defect-Correction-Report.md) · [Register](Corrections/Updated-Defect-Register.xlsx) · [Regression](Corrections/Regression-Test-Report.md) | [Consistency review](Corrections/Documentation-Consistency-Report.md) · [PR and Jira drafts](Corrections/Delivery-Drafts.md) |

## Evidence key

T01–T52 refer to [Django methods](Evidence/submission-tests.txt). B01–B21 follow the workflow array in [Chrome results](Evidence/browser-verification.json). See [all 314 results](Evidence/automated-tests.txt), [command output](Evidence/command-results.txt), [fault replay](Evidence/defect-replay.txt) and [earlier layout measurements](Evidence/before-navigation.json). M01–M25 identify human cases in the workbook. As an account name M01 is the demo manager.

The Evidence folder retains the three original pb04-* examples. The paired before-review and after-review images come from controlled runs with E01. Compare [375 px before](Evidence/before-review-375.png) and [after](Evidence/after-review-375.png). See [the pending week](Evidence/after-pending.png), [manager queue](Evidence/after-manager.png) and [rollback](Evidence/rollback.png). Browser automation does not establish human acceptance.

## Diagrams and printable material

| View | Edit | Read |
| --- | --- | --- |
| Use Case | [Draw.io](Diagrams/Use-Case.drawio) | [PDF](Diagrams/Use-Case.pdf) |
| Activity Diagram | [Draw.io](Diagrams/Activity-Diagram.drawio) | [PDF](Diagrams/Activity-Diagram.pdf) |
| Sequence Diagram | [Draw.io](Diagrams/Sequence-Diagram.drawio) | [PDF](Diagrams/Sequence-Diagram.pdf) |
| ER Diagram | [Draw.io](Diagrams/ER-Diagram.drawio) | [PDF](Diagrams/ER-Diagram.pdf) |
| UI Wireframes | [Draw.io](Diagrams/UI-Wireframes.drawio) | [PDF](Diagrams/UI-Wireframes.pdf) |

[Printable tests](Developer-Test-Report.pdf) · [Printable defect report](Corrections/Defect-Correction-Report.pdf) · [Printable migration notes](Developer-Documents/Database-Changes.pdf) · [Printable business rules](Business-Rules.pdf)

[MPMT-10](https://surge-global-team.atlassian.net/browse/MPMT-10) · Application commit `08a996e` · Branch `feature/pb04-timesheet-submission`. Identify the handover commit with `git log -1 -- docs/PB04`.
