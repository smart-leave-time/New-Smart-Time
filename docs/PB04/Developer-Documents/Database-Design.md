# Data model and transaction boundaries

**PB04 · MPMT-10** · 18 December 2026 · Developer verification · QA pending

A weekly sheet belongs to one employee. An employee reports to one manager. The manager list follows that current link and filters pending_review. The user account can be a sender. Each real submission links one account to one sheet and one submitted amount and instant. The schema uses foreign keys so historical events can remain if review cycles are introduced later.

## Cardinalities

- EmployeeProfile 1 → 0..many Timesheet. Public reference is unique. Employee plus Monday is unique.
- Timesheet 1 → 0..many TimesheetSuggestion. One source type, reference and day per week. Deletion follows the parent subject to source and decision guards.
- Timesheet 1 → 0..many ManualTimesheetEntry. Each save UUID is unique within a sheet. The parent is protected.
- Timesheet 1 → 0..many TimesheetSubmission in the relationship design. The current one-cycle rule admits only one event, enforced by an insert trigger. The sender and sheet use PROTECT. There is no permanent one-to-one restriction on submission history.
- Timesheet 1 → 0..1 LegacyPendingSheet. This one-to-one primary key is the parent ID. The marker follows deletion of its imported parent. It contains no submission data.

## State and persistence

Draft → Pending review is PB04's only transition. The conditional update and subsequent event insert share a transaction. Rejected and approved are existing states. PB04 permits no transition out of those states. Rejected work suggestions are individual decisions, separate from a week status.

SQLite serialises writes. The affected-row count and state predicate decide which submit can win. On a pre-commit lock the service begins a fresh attempt and checks the version again. A submission insert that fails rolls back the pending state. Direct outside writes do not constitute a supported submission. Diagnostics report a pending week that has neither event nor marker.

For a future authorised PB05 design, first agree the cycle identity, reason, permitted roles and history retention. A new migration would replace only the necessary guards and validate earlier records. Do not drop event history.

[Editable ER diagram](../Diagrams/ER-Diagram.drawio) · [Printable ER diagram](../Diagrams/ER-Diagram.pdf) · [Dictionary](Data-Dictionary.md)
