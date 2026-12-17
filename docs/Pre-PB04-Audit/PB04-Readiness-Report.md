# PB04 readiness decision

**Smart Time and Leave Assistance** · Independent audit · 17 December 2026 · `main` at `1fe2e22`

[Master report](Master-Audit-Report.md) · [Evidence workbook](Requirements-Traceability-Matrix.xlsx) · [Defects and decisions](Defect-Register.xlsx) · [Manual checks](Manual-Testing-Checklist.xlsx)

> **CORRECTIONS REQUIRED BEFORE PB04**

The current employee workflow produces a valid saved draft. A privileged administrator can change the amount shown to a manager without changing any work entries. This breaks an existing assumption about recorded hours and blocks reliance on a future lock. No submission feature was required to reproduce it.

## 1. Existing prerequisites

| Prerequisite | Evidence from the current build | Assessment |
| --- | --- | --- |
| Signed-in employee and ownership | I02–I06 and I17, `portal/permissions.py` 5–18. E02 and M01 could not change E01. Anonymous writes redirected. | Verified |
| One employee and one weekly record | Sunday and Wednesday resolved to one Monday draft. T226 covers competing loads. The existing unique constraint preserved the first row in I30. | Correct identity, D02 interrupts creation in one forced case |
| Draft, entries and review state | I18–I21, I25 and B15–B26 demonstrate final values, original references, rejection, separate Friday work and manual persistence. Reviews do not reopen on refresh. | Verified for supplied data |
| Supported projects | I47 had one active assignment and zero selectable feed names. Project tasks do not generate recorded work. `portal/forms.py` 44–56 implements the documented demo choices. | Clarify the supported population |
| Accurate total for review | 0.50 + 2.50 + 1.25 = 4.25. I23–I24 preserved 2.00 in legacy work. All 11 shared sheets reconciled on read. I48–I49 demonstrated unsupported admin changes. | **Blocked by D01** |
| Duplicate requests | Identical manual save ID counts once. Reusing the same ID for different content fails. T228–T229 also cover concurrent manual saves. | Verified on draft |
| Locked data | I27–I29 held the same test draft at 4.50 under pending_review, approved and rejected. Manual and suggestion POSTs returned 403. Child update and deletion attempts failed. Admin could still modify a parent total. | Existing partial protection |
| Responsible manager | Pending TS01 and TS02 were available to M01, TS03 to M02. Only the pending fixture was readable by the manager in I27–I29. The draft never appeared in that queue. | Verified scope for existing data |
| History | Timesheet has created_at, updated_at, owner, Monday and status. Current states are draft, pending_review, approved and rejected. The shared admin log contained zero entries. No submit actor, submission time or transition history was found. | Design required inside PB04 |
| Future correction | A rejected sheet currently remains read-only. An individual rejected suggestion is a separate concept. | PB05 decision, no present failure |

## 2. Corrections and proof required before starting

1. **Blocker D01.** Remove independent editing of the computed total through the ordinary admin form. Review direct changes to owner, Monday and status as part of the same access decision. Keep legacy opening hours intact. Define a deliberate, authorised way to investigate discrepancies. Never silently replace an inconsistent total on submission.
2. **Regression for D01.** On a clean database repeat I48 and I49. A draft supported by 4.50 must remain 4.50 when an admin attempts 5.00. A pending sheet supported by 6.00 must still show 6.00 to its manager after an attempted 7.00 change. Verify a subsequent legitimate employee save on the draft, and continued denial on the pending sheet. Query every affected component independently.
3. **D02.** Correct the unhandled generated-reference collision in `portal/views.py` 124–154 and retest the two distinct weeks. A bounded retry or safe prompt must preserve week one. Repeat T226 for the same-week case. This is a medium priority reliability correction on the path to a submittable draft.
4. **Scope decisions.** Record the answers below that determine submission. Resolve PB01's outstanding data scope and establish the PB011 baseline for backlog acceptance. Leave data does not participate in the verified time sum. D03–D05 need project follow-up but were not shown to corrupt recorded time. No project-to-sheet migration is a prerequisite under the stated working rules.
5. **Recheck on the corrected commit.** Repeat ordinary Django checks, the whole regression suite, I19, I27–I31, I48–I49 and a manager/employee browser round trip. Compare the same fixture totals and ensure existing records reconcile. Use the manual checklist for human acceptance. A successful retest has not yet occurred.

## 3. Work inside PB04

The current acceptance source is [MPMT-10](https://surge-global-team.atlassian.net/browse/MPMT-10). Implementing these items is outside this audit.

- Present the employee’s own week, recorded breakdown and unresolved items. Explain which issues need action under the agreed policy. Use a deliberate submit action protected by POST and CSRF.
- Resolve the authenticated owner and Monday on the server. In a single transaction recheck the current state, rederive recorded hours from opening, confirmed final values and manual entries, then verify consistency, week bounds and policy. Keep the same sheet identity.
- Change a valid draft to Pending review exactly once. Record the submitting user and time. A small history of sheet, actor, time, old and new states is an MVP option if repeated review cycles must be traceable. Agree the minimum evidence first.
- Ensure competing saves and retries cannot change the accepted total. In SQLite test an atomic conditional transition and the busy case. A read followed by a later unconditional update would leave a race. An unsuccessful attempt should leave the week unchanged and provide recoverable feedback.
- Keep the new state read-only through UI, direct POST, reload, suggestion regeneration, permitted admin paths and relevant storage rules. The correct manager should see one pending record and its reconciled hours. Other managers must see no new record.

Suggested acceptance checks for PB04 itself include duplicate submit, two tabs, a competing manual save, stale data, another employee, a wrong manager, anonymous access, missing token, locked reload, prior opening hours, missing schedule and a failed transaction. These scenarios have **not** been run against PB04.

## 4. Work inside PB05

[MPMT-11](https://surge-global-team.atlassian.net/browse/MPMT-11) assigns direct-team review, approval and return with a required reason to PB05. A return must show Needs correction and the reason. The employee corrects and resends the same record. Approved hours count towards approved totals. Decide whether the legacy rejected state maps to Needs correction or needs a separate state. Preserve old records and distinguish suggestion decisions from week decisions. Do not add review, approval or reporting to PB04 on the strength of the old roadmap.

## 5. Decisions requiring a business owner

| Decision | Concrete case for the owner |
| --- | --- |
| Unresolved work | E01 has 4.25 recorded and Friday JT01 still unconfirmed. At the fixed clock six suggestions remain, two blank. Decide whether all must be resolved, only missing times must be addressed, or acknowledgement is enough. |
| Short or empty weeks | Decide how zero hours, unscheduled days, future weeks, missing schedules, holidays and partial weeks are treated. A capacity figure alone does not imply a minimum. |
| Warnings | E01's Wednesday has 9 suggested hours against 8. Decide whether to warn, block or require explanation for overload, unknown duration or overlap. Distinguish remaining suggestions, confirmed work and planned project hours. |
| Prior work | TS04 carries 2.00 without dates. Decide how to display and attest existing work. A mismatched total should block submission pending a trusted reconciliation. |
| Manual work | Decide whether to support active members whose feeds have never supplied a project. Define the source of selectable names if broader coverage is needed. |
| Manager and history | Decide whether a manager change moves an already pending sheet, who may make exceptional corrections, and what evidence of each submission must survive resending. |

**Conclusion.** The application has reusable ownership, draft and manager filtering. D01 is sufficient to withhold approval. The decision does not depend on the absence of PB04 or PB05. No corrections, submission, locking or manager-review feature were implemented.
