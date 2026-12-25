# PB-06 Request Leave — BA review draft v0.3

25 December 2026 · Sprint 2 · Smart Time and Leave Assistance

**Status:** revised draft for BA/PO review, not approved. This pack supersedes earlier PB-06 drafts. The user story and AC-1–AC-3 in [Jira MPMT-12](https://surge-global-team.atlassian.net/browse/MPMT-12) remain unchanged. [PR #28](https://github.com/smart-leave-time/New-Smart-Time/pull/28) contains the documentation changes.

## Current artifacts

- [Business rules and use case](01-Requirements/PB06-Business-Rules.docx): BR-01–BR-12, Q1–Q12 and review sign-off.
- [Sample data and expected checks](01-Requirements/PB06-Sample-Data.xlsx): date parsing examples and 21 flow checks; expectations, not executed test results.
- [UI wireframe](02-Design/PB06-UI-Wireframe.pdf): four screens, shared confirmation and saved result.
- [Activity diagram](Diagrams/Sprint-2-AD-PB-06-Request-leave.png) · [PlantUML source](Diagrams/Source/Sprint-2-AD-PB-06-Request-leave.puml).
- [Sequence diagram](Diagrams/Sprint-2-SD-PB-06-Request-leave.png) · [PlantUML source](Diagrams/Source/Sprint-2-SD-PB-06-Request-leave.puml).
- [Use case diagram](Diagrams/Sprint-2-UC-PB-06-Request-leave.png) · [PlantUML source](Diagrams/Source/Sprint-2-UC-PB-06-Request-leave.puml).

The three diagrams were simplified after v0.3 for the project report. They follow the same v0.3 rules. Access checks, the second date check on Send, submission IDs and transaction protection (BR-01, BR-08, BR-09, BR-12) are described in the business rules, not drawn. In the activity diagram, the circles marked A are connectors: the flow continues at the A before Validate dates.

## PB-06 business flow

Active employee → text request or date picker → clarify unclear text once, otherwise use date picker → validate dates → confirm full/half day (Morning/Afternoon for one-date half day) → Send request. Change dates requires a fresh review; Cancel saves nothing.

On Send, verify access and the reviewed values. A matching saved submission (employee, submission ID and confirmed values) returns its original result before current-date checks, even after the requested date. Reject reuse of an ID with different values. For a new submission, revalidate dates and duration, then check overlap and insert once as Pending validation in the same transaction with concurrency protection. Reject the entire overlapping range. Full days overlap both halves; Morning and Afternoon do not overlap each other. No pre-confirmation write.

## Sprint 2 boundary

- PB-06: capture and confirm the employee's request. Pending validation is a proposed refinement of the backlog's Pending label.
- PB-07: eligibility, leave balance, public holidays and chargeable days; refuse ineligible requests with reason.
- PB-08: workload, team absence and deadline warnings; OK/Warning/Blocked remain advisory for eligible requests.
- PB-09: assigned manager approves or rejects; deduct balance once on approval.
- PB-10: synchronise approved leave into the timesheet and team calendar.

PB-06 does not approve leave, deduct balance, expose a request to the manager queue, or update calendars/timesheets.

## Review and handoff

Confirm Q1–Q12 and the proposed rules with the actual BA/PO before treating this draft as an approved implementation baseline. No BA decisions are represented as approved. If a proposed rule changes, align the six artifacts and Jira before development. Keep AC-1–AC-3 and backlog scope unchanged.
