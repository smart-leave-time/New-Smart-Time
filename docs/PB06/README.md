# PB-06 Request Leave — BA review draft v0.3

25 December 2026 · Sprint 2 · Smart Time and Leave Assistance

**Status:** draft v0.3, provisionally accepted for development, not yet confirmed by the BA or Product Owner. On 29 December 2026 Claude (AI), acting for the BA at Sanjay Raja's request while the BA is unavailable, accepted the suggested answers to Q1–Q12 unchanged. This pack supersedes earlier PB-06 drafts. The user story and AC-1–AC-3 in [Jira MPMT-12](https://surge-global-team.atlassian.net/browse/MPMT-12) remain unchanged. [PR #28](https://github.com/smart-leave-time/New-Smart-Time/pull/28) contains the documentation changes.

## Current artifacts

- [Business rules and use case](01-Requirements/PB06-Business-Rules.docx): BR-01–BR-12, Q1–Q12 and review sign-off.
- [Sample data and expected checks](01-Requirements/PB06-Sample-Data.xlsx): date parsing examples and 21 flow checks; expectations, not executed test results.
- [UI wireframe](02-Design/PB06-UI-Wireframe.pdf): four screens, shared confirmation and saved result.
- [Activity diagram](Diagrams/Sprint-2-AD-PB-06-Request-leave.png) · [SVG source](Diagrams/Source/Sprint-2-AD-PB-06-Request-leave.svg).
- [Sequence diagram](Diagrams/Sprint-2-SD-PB-06-Request-leave.png) · [SVG source](Diagrams/Source/Sprint-2-SD-PB-06-Request-leave.svg).
- [Use case diagram](Diagrams/Sprint-2-UC-PB-06-Request-leave.png) · [SVG source](Diagrams/Source/Sprint-2-UC-PB-06-Request-leave.svg).

The three diagrams are simplified for the project report and presentation, and follow the v0.3 rules. After Send they show the BR-09 order: access and confirmed details, then a matching saved submission, then dates and overlap. Submission IDs and transaction protection (BR-08, BR-09, BR-12) appear only as plain wording and notes; the business rules hold the detail.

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

The stand-in answers and review are in sections 5 and 6 of the business rules (Part A). Part B is left empty for the BA, with two points to confirm: the wording of Change dates in main flow step 5, and how BR-03 treats a recent date typed without a year. The stand-in review is not BA approval. If the BA changes an answer, align the six artifacts, Jira and any PB-06 code. Keep AC-1–AC-3 and backlog scope unchanged.
