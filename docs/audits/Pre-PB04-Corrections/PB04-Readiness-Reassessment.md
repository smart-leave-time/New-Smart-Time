# PB04 readiness reassessment

**Smart Time and Leave Assistance** · Pre-PB04 corrections · 17 December 2026 · `main` at `1fe2e22` with uncommitted corrections

[Corrections](Defect-Correction-Report.md) · [Regression tests](Regression-Test-Report.md) · [Defect register](Updated-Defect-Register.xlsx) · [Manual retest](Manual-Retest-Checklist.xlsx) · [Documentation gaps](Documentation-Gap-Report.md) · [Study guide](Correction-Study-Guide.md) · [Original readiness decision](../Pre-PB04-Audit/PB04-Readiness-Report.md)

> **Developer reassessment: TECHNICAL BLOCKERS CORRECTED · READY FOR INDEPENDENT REASSESSMENT**
>
> D01, which blocked PB04, is corrected, and so is the D02 reliability defect. Both were retested on clean data. The automated suite (262 of 262), the independent scenario re-run (17 of 17) and the Chrome checks (20 of 20) pass.
>
> PB04 should start only when two things are done:
> 1. An independent reassessment confirms these results on a committed revision of the corrections.
> 2. The business analyst records the PB04 entry decisions listed in section 4.
>
> This is a self-assessment by the developer who made the corrections. It is not QA approval. **PB04 has not been started.**

## 1. The audit's prerequisites

The audit's readiness report, section 2, listed five things to do before PB04.

| # | Audit prerequisite | Status | Evidence |
| --- | --- | --- | --- |
| 1 | **Blocker D01.** Stop independent editing of the calculated total. Review owner, week and status. Keep legacy opening hours. Provide a safe way to investigate discrepancies. Never silently replace a total. | **Done** (developer verified) | The timesheet admin is view-only with a read-only breakdown, and `check_records` reports without changing anything. Opening hours are untouched. |
| 2 | **D01 regression.** Repeat I48 and I49 on a clean database. Check the next legitimate employee save and continued denial on the pending sheet. Query every component independently. | **Done** | I48: 403, 4.50 kept, next save 4.50 → 5.50. I49: 403, 6.00 kept, manager sees 6.00. I27–I29: admin 403 in every locked state. The breakdown is queried separately. |
| 3 | **D02.** Correct the reference collision. A limited retry or safe prompt must keep week one. Repeat T226. | **Done** | I30: two sheets, first unchanged. I31: clear message, nothing saved. T226 passes. A concurrent collision test was added. |
| 4 | **Scope decisions.** Record the answers that determine submission. Resolve the PB01 data scope and the PB11 baseline. | **Open: business decisions** | See section 4 and the [gap report](Documentation-Gap-Report.md) |
| 5 | **Recheck on the corrected commit.** Django checks, the full suite, I19, I27–I31, I48–I49, a browser round trip, totals reconciled. | **Done by the developer on the working tree**. An independent recheck is pending, and the corrections are not committed (as instructed). | [Regression report](Regression-Test-Report.md) |

## 2. Prerequisites the current build must meet

| Prerequisite | Audit assessment | Now | Evidence |
| --- | --- | --- | --- |
| Signed-in employee and ownership | Verified | Verified | E01-OTH: E02 gets 403 on view, decision and manual |
| One employee and one weekly record | Correct identity, but D02 interrupted creation | **Verified** | I30, I31, T226 and the concurrent collision test |
| Draft, entries and review state | Verified for the supplied data | Verified | I19, I20, I25, E01-UI |
| Supported projects | Clarify the supported population | Unchanged: decision BA-01 | I25, G02 |
| Accurate total for review | **Blocked by D01** | **Verified** | Admin is view-only. Every total reconciles. `check_records` reports none different. |
| Duplicate requests | Verified on drafts | Verified | E01-DUP: replays counted once |
| Locked data | Partial: admin could change the parent total | **Verified** | I27–I29: employee 403, model and bulk refused, admin 403 |
| Responsible manager | Verified | Verified | E01-MGR. Pending TS01 visible to M01 only. |
| History | Design needed inside PB04 | Unchanged: PB04 | No submitter or time fields yet |
| Future correction | PB05 decision | Unchanged: PB05 | Legacy rejected state |

## 3. Audit areas and what the corrections changed

These are the audit's areas and the deductions it explained. No new score is given here: rescoring belongs to the independent reassessment.

| Area | Audit result | Deductions the corrections address | Still open |
| --- | --- | --- | --- |
| PB01 | Partial · 71/100 | The admin write path, which limited backend and security assurance, is removed | Leave data (G01), deployment settings (G04) |
| PB02 | Core verified · 89/100 | The I30 server failure is fixed with a limited retry and feedback | PB02 rules still proposals (BA-03) |
| PB03 | Partial · 88/100 | I48 and I49 are fixed and every total reconciles | Manual project choices (BA-01) |
| PB011 | Partial · 79/100 | The AC1 accent exception (D03) and the B07/B09 feedback issues (D05, D04) are fixed | Baseline and backlog differences (BA-04 to BA-07, BA-12, BA-13), inactive assignees (BA-02) |
| Database integrity | Qualified | Admin can no longer make a total diverge, and a read-only check exists | Direct database writes remain possible. A Unicode name index is for production. |
| Automated testing | 229 of 229 | 262 of 262, including 33 new tests that fail on the uncorrected code | — |
| Manual testing | Pending | Still pending | [Manual retest checklist](Manual-Retest-Checklist.xlsx) |
| Documentation | Conflicts | This folder documents the corrections and the open decisions | Existing documents not updated (gap report, section 12) |
| PB04 readiness | Blocked | The technical blockers are corrected | Independent reassessment and BA decisions |

## 4. Decisions the business owner must record before PB04 acceptance

These shape PB04's acceptance criteria. They do not stop technical design from starting.

| Decision | A concrete case |
| --- | --- |
| Unresolved work (G05) | E01 has 4.25 h recorded while other suggestions are still unconfirmed. Must all be resolved, only the missing hours, or is an acknowledgement enough? |
| Short or empty weeks (G05) | How to treat zero hours, unscheduled days, future weeks, missing schedules, holidays and partial weeks |
| Warnings (G05) | E01's Wednesday has 9 suggested hours against 8 scheduled. Warn, block, or ask for an explanation? |
| Prior work (G05) | TS04 carries 2.00 h of opening hours with no dates. How is it shown and confirmed at submission? |
| A total that does not match (BA-09, BA-11) | Should submission refuse when the stored total differs from its entries? Who may correct it, and how is that recorded? |
| Manager change (BA-10) | Should a pending sheet move when the employee's manager changes? |

## 5. What PB04 itself must deliver

This is the audit's PB04 scope, confirmed and still valid:

- **The employee's week before sending:** their own week, the recorded breakdown and anything unresolved, with a deliberate submit action protected by POST and CSRF.
- **One transaction for submission:**
  - Resolve the owner and Monday on the server.
  - Recalculate the total with `hours_breakdown()`.
  - Check consistency and the agreed policy.
  - Change draft to Pending review exactly once, with a conditional update.
- **A record of who submitted and when,** plus whatever minimum history is agreed.
- **A lock that holds everywhere:** UI, direct POST, reload, suggestion regeneration and admin. Admin is already view-only.
- **The PB04 acceptance checks:** duplicate submit, two tabs, a competing manual save, stale data, another employee, the wrong manager, anonymous access, a missing token, a locked reload, prior opening hours, a missing schedule and a failed transaction.

## 6. What the independent reassessment should repeat

1. Commit or snapshot the working tree so the reassessment has a fixed revision.
2. Run `python manage.py check`, `makemigrations --check --dry-run`, `migrate --check`, `showmigrations` and `test --verbosity 2`. Expect 262 of 262.
3. Repeat I19, I27–I31, I48–I49 and T226 on a clean database. Repeat B07, B09 and B10 in a browser.
4. Run `python manage.py check_records` on the shared database. Expect no differences.
5. Complete the [manual retest checklist](Manual-Retest-Checklist.xlsx) on a real phone and a second browser.

## 7. Conclusion

- **Corrected:** the integrity problem that blocked PB04 (D01), the draft-creation failure (D02), and the three PB11 issues (D03, D04, D05).
- **Preserved:** existing behaviour and records.
- **Still pending:** the business decisions and the independent confirmation.
- **No PB04 work was started.** The recommended next step is the independent Codex reassessment.
