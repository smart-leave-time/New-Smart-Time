# PB05 requirements

## Source and approval status

PB05 is the Sprint 1 story “Timesheet Approval & Fixes”. The PB05 row was inspected in both supplied Desktop `Product Backlog.xlsx` workbooks, the earlier `Smart-Time-and-Leave-Merged-Backlog.xlsx`, and the repository's [backlog proposal](../../Planning/Product%20Backlog%20-%20Sprint%202%20Proposal.xlsx). All agree on approval, return with a reason, correction/resending, and approved totals. The proposal remains a proposal; matching wording does not establish a new BA approval.

User story: as a manager, review correct employee hours through approval or return; as an employee, fix and resend a returned sheet.

## Functional requirements

| ID | Required behavior |
| --- | --- |
| R01 | A signed-in manager reviews only current direct reports' Pending review sheets. Drafts remain private. |
| R02 | Show employee name/ID, week, individual confirmed/manual entries, recorded total, excluded suggestions, warnings and real submission history. |
| R03 | Approve only the latest real pending submission, recording authenticated reviewer and timestamp atomically with Approved status. |
| R04 | Return the latest real pending submission with a nonblank reason; display Needs correction using internal `rejected`. |
| R05 | The owner may add, edit or remove manual entries only while their real returned cycle permits correction. |
| R06 | The owner may reopen confirmed/rejected suggestions on that returned cycle, then explicitly confirm or reject them again. Retain original source evidence. |
| R07 | Reuse PB03 positive two-decimal hours, project/date validation, recorded-hour calculation and 168-hour weekly maximum. Draft editing remains unchanged. |
| R08 | Reuse PB04 readiness rules and stale-summary checks for resubmission. Create one new event and immutable snapshot per legitimate cycle. |
| R09 | Allow repeated correction/review cycles, retaining all earlier totals, entry snapshots, reasons, reviewer accounts and timestamps. |
| R10 | Recheck the current manager, pending status and submission ID when deciding. Old forms cannot decide a newer cycle. |
| R11 | Show separate all-week approved totals: own sheets for an employee, current team's sheets for a manager. Preserve recorded/pending totals and exclude unconfirmed suggestions. |
| R12 | Keep legacy pending sheets without real submission evidence visible but unavailable for review. Never invent submissions, dates or reviewers. |

## Confirmed implementation decisions

The user selected P5-1 through P5-4 in the completion brief and confirmed the following in this development session on 20 December 2026: returned-only manual add/edit/remove and suggestion reopening; immutable submission snapshots; pending-only manager detail access; all-week approved dashboard totals; read-only legacy pending review; 2,000-character return reasons; previous reviewers and reasons visible to owners and currently authorized managers whenever the sheet is accessible.

Imported final-status records remain historical imports. They are not retroactively assigned decisions. Approved imports stay locked and contribute their existing approved amount. A status-only returned import without a real return decision does not authorize correction.

## Boundaries and dependencies

PB01 supplies authentication and reporting relationships, PB02 suggestions/schedules, PB03 recorded work, PB04 submission validation/history. PB11/PB12 integrity rules stay intact. No leave feature, report filter, ordinary draft deletion UI or real Calendar/Jira integration is introduced. The 24-hour daily limit was added on 2 January 2027.

**BA acceptance, 2 January 2027.** Warun, the Business Analyst, wrote that the PB-05 requirements are acceptable for the MVP. A returned week has the status **Needs correction** and can be corrected and resubmitted with no limit on attempts. The employee's current manager approves, also for weeks already waiting. See [Remaining BA decisions](../../Sprint-1-Review/Remaining-BA-Decisions.md).

Independent human QA is pending.
