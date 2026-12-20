# PB05 — Manager timesheet approval and return

Managers approve real pending submissions or return them with a reason. Owners correct returned entries and resubmit the same week. Each cycle keeps its submission total, entry snapshot, original reviewer and decision.

Developer implementation and verification; **formal BA acceptance and independent human QA remain pending**. User confirmations are technical implementation decisions, not BA sign-off. Sprint 2 is excluded.

- [Requirements](01-Requirements/Requirements.md), [business rules](01-Requirements/Business-Rules.md), [acceptance criteria](01-Requirements/Acceptance-Criteria.md), [access rules](01-Requirements/Access-Rules.md).
- [Editable design](02-Design/PB05.drawio), with individual use-case, activity, sequence, ER, status and wireframe files alongside it.
- [Technical overview](03-Development/Technical-Overview.md), [database changes and safe recovery](03-Development/Database-Changes.md), [progress](03-Development/Development-Progress.md).
- [Developer evidence](04-Testing/Developer-Test-Report.md), [QA handover](04-Testing/QA-README.md), [test setup and demonstration](04-Testing/Test-Environment-Setup.md).

Migration: `0017_pb05_review_cycles`, based on `0016_pb12_linked_ids`. PB07 remains separate; its provisional 0017 needs future reconciliation before integration. Never apply this branch's migration to the preserved original database without separate approval.
