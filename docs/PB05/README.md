# PB05 — Manager timesheet approval and return

Managers approve real pending submissions or return them with a reason. Owners correct returned entries and resubmit the same week. Each cycle keeps its submission total, entry snapshot, original reviewer and decision.

Developer implementation and verification; **formal BA acceptance and independent human QA remain pending**. User confirmations are technical implementation decisions, not BA sign-off. Sprint 2 is excluded.

The subsequent [targeted final review](04-Testing/Targeted-Final-Review.md) fixes complete returned-cycle transitions and consistently selects the latest submission by cycle ID. Its final-commit regression results are recorded in PR #18 and the final review response.

- [Requirements](01-Requirements/Requirements.md), [business rules](01-Requirements/Business-Rules.md), [acceptance criteria](01-Requirements/Acceptance-Criteria.md), [access rules](01-Requirements/Access-Rules.md).
- [Diagrams](Diagrams/) · [Test cases](Test-Cases/QA-Test-Cases-PB-05-Approve-or-return.xlsx) · [Evidence](Evidence/README.md). An automated browser run on 21 December 2026 passed 25 of 25 [test cases](Test-Cases/QA-Test-Cases-PB-05-Approve-or-return.xlsx), see the [evidence](Evidence/README.md). Nusaiba (QA) still has to check it.
- [ER diagram, status diagram and wireframes](02-Design/).
- [Technical overview](03-Development/Technical-Overview.md), [database changes and safe recovery](03-Development/Database-Changes.md), [progress](03-Development/Development-Progress.md).
- [Developer evidence](04-Testing/Developer-Test-Report.md), [QA handover](04-Testing/QA-README.md), [test setup and demonstration](04-Testing/Test-Environment-Setup.md).

Migrations: `0017_pb05_review_cycles`, based on `0016_pb12_linked_ids`, followed by corrective `0018_pb05_complete_resubmission`. PB07 remains separate; its provisional 0017 needs future reconciliation before integration. Never apply this branch's migrations to the preserved original database without separate approval.
