# PB04 final verification

**PB04 · MPMT-10** · 18 December 2026 · Developer verification · QA pending

**Technical development verified on the local feature branch. Independent review, human QA, publication and merge are pending.** This is the implementing assistant’s repeat verification. No second reviewer is represented.

## Delivery assessment

| No. | Area | Status | Evidence or boundary |
| --- | --- | --- | --- |
| 1 | PB04-D01 | VERIFIED PASS | T05 T07 T13 T14 T16 T17. Parent, account, deletion and replacement checks. |
| 2 | PB04-D02 | VERIFIED PASS | T01–T04 T06 T08–T12 T15 T50. Event and diagnostic checks. |
| 3 | PB04-D03 | VERIFIED PASS | T23–T28 T43 T44 and B04 B05 B17 B20. Stale review refused. |
| 4 | PB04-D04 | VERIFIED PASS | T18–T22 T46 T48 and B06. Rollback, retry and lost acknowledgement. |
| 5 | PB04-D05 | VERIFIED PASS | B03, paired images and six viewport measurements. |
| 6 | Frontend | VERIFIED PASS | Four screens across six widths, real Chrome submit and sign-out. |
| 7 | Backend | VERIFIED PASS | T38–T52 and B07–B15. Atomic update, authorised access and restricted queue. |
| 8 | Database protection | VERIFIED PASS | 34 existing and six added SQLite triggers. Model and bulk rejection cases. |
| 9 | Migration verification | VERIFIED PASS | Fresh suite, disposable 0007 upgrade, reversal, valid event and invalid-event rejection, working upgrade. |
| 10 | Data preservation | VERIFIED PASS | All 13 prior portal tables identical to backup, three legacy markers, no invented sends. |
| 11 | Automated testing | VERIFIED PASS | 314 passed on four full post-correction runs. Zero failures, errors and skips. |
| 12 | Previous regression | VERIFIED PASS | 286 of 286 original methods retained. Four race methods repeated 15 times. |
| 13 | Browser testing | VERIFIED PASS | 21 Chrome observations, 24 page/width combinations, no uncaught page error observed. |
| 14 | Manual testing | NOT VERIFIED | M01–M25 await human execution. No tester results entered. |
| 15 | Documentation | VERIFIED PASS | Markdown, PDF, Draw.io and Excel package with source and test references. |
| 16 | Technical study guide | VERIFIED PASS | Source extracts, explanation by line, practical examples, exercises and viva answers. |
| 17 | QA handover | VERIFIED PASS | Manual workbook, eight scenario groups, setup, blank log and unsigned acceptance form. |
| 18 | Git branch correction | VERIFIED PASS | Feature branch based on 2116eb2. Original changes matched the backup. |
| 19 | Git commits | VERIFIED PASS | 1f3b1ae, 1e79498, 08a996e and the handover commit containing this report. |
| 20 | GitHub push | PENDING APPROVAL | No feature branch published. Owner approval needed. |
| 21 | Pull request | PENDING APPROVAL | Proposed description and base branch prepared. No live PR. |
| 22 | Merge status | BLOCKED | Independent review, QA acceptance and explicit merge authority are outstanding. |
| 23 | Jira readiness | VERIFIED PASS | Update drafted for MPMT-10. Actual edit requires approval. |

## Current development checks and reconstructed baseline

| Check | Requirement | Before (mapped) | Current | Evidence | Verified behaviour | Remaining boundary | Location in portal/ |
| --- | --- | --- | --- | --- | --- | --- | --- |
| PB04-01 | Authenticated employee | PASS | VERIFIED PASS | T49 | Anonymous users redirect and managers receive 403. | Uses Django sessions. | views.py 305–313, 528–531 |
| PB04-02 | Employee ownership | PASS | VERIFIED PASS | T25 T49 B15 | Other employee cannot review, send or edit the sheet. | Identity comes from the session. | permissions.py 5–18, submission.py 182–191 |
| PB04-03 | Draft submission option | PASS | VERIFIED PASS | T31 T39 B09 | Only an eligible draft offers the link. | An empty week needs work. | templates/portal/my_timesheet.html 45–57 |
| PB04-04 | Read-only review | PASS | VERIFIED PASS | T39 B01 | Reads and signs one consistent view without writing work. | GET cannot submit. | views.py 568–590, submission.py 76–123 |
| PB04-05 | Recorded hours | PASS | VERIFIED PASS | T39 B01 | 3.00 confirmed plus 1.25 manual gives 4.25. | Opening work has no daily date. | entries.py 22–37 |
| PB04-06 | Refuse empty week | PASS | VERIFIED PASS | T31 T36 B16 | Zero or suggestions alone cannot be sent. | A forged POST also fails. | submission.py 53–59 |
| PB04-07 | Short week | PASS | VERIFIED PASS | T34 B02 | Shows 35.75 h less than the 40 h plan and allows sending. | No automatic padding. | submission.py 85–93 |
| PB04-08 | Daily warning | PASS | VERIFIED PASS | T29 T30 T32 B02 | Shows 9 against 8 and a Saturday overage. Submission succeeds. | Missing schedule policy is provisional. | submission.py 97–114 |
| PB04-09 | Exclude unconfirmed and rejected work | PASS | VERIFIED PASS | T36 T39 T41 B02 | Only confirmed final hours qualify. Counts include missing durations. | Counts depend on the sample clock. | entries.py 22–37, submission.py 93–96 |
| PB04-10 | Opening hours | PASS | VERIFIED PASS | T33 B18 B19 | TS04 sends exactly 2.00 without inventing dates. | Imported work remains undated. | entries.py 22–37 |
| PB04-11 | Inconsistent hours | PASS | VERIFIED PASS | T35 T11 | A mismatch blocks the send and stays available for review. | Remediation policy pending. | submission.py 53–59, 190–196 |
| PB04-12 | POST and CSRF | PASS | VERIFIED PASS | T27 T49 | Tokenless write 403. Unsupported method 405. Invalid version refuses send. | Use a fresh review. | views.py 528–566, templates/portal/send_week.html 74–78 |
| PB04-13 | Draft becomes Pending review | PASS | VERIFIED PASS | T41 B07 | Conditional change and one matching event at 4.25. | No automatic approval or return. | submission.py 160–209 |
| PB04-14 | Repeated and competing sends | PASS | VERIFIED PASS | T28 T40 T51 T52 B08 B20 | One winning transition. Stale edits and replay add no evidence. | SQLite concurrency tested locally. | submission.py 150–165, 173–209 |
| PB04-15 | Employee and admin lock | PASS | VERIFIED PASS | T42 T45 B09 B10 B11 | Reload and re-login retain read-only status. Direct edits refused. | No exceptional correction UI. | views.py 225–298, admin.py 45–98 |
| PB04-16 | Manager list and team boundary | PASS | VERIFIED PASS | T38 B12 B13 B14 | One 4.25 row for M01. M02 cannot open it. | Current reporting line applies. | permissions.py 5–18, views.py 84–131 |
| PB04-17 | Parent record protection | PARTIAL | VERIFIED PASS | T05 T07 T13 T14 T16 T17 | Model, update, bulk, replacement and deletion attempts fail on sent work. | Protection starts with a real event. | models.py 94–108, migrations/0008_protect_submissions.py |
| PB04-18 | Submission history | PARTIAL | VERIFIED PASS | T01–T04 T06 T08–T12 T15 T50 | Reject invalid first events, duplicates, edits and deletion. Diagnostics flag corruption. | Imported pending weeks carry a marker only. | models.py 362–409, migrations/0007 and 0008, management/commands/check_records.py |
| PB04-19 | Stale review rejection | PARTIAL | VERIFIED PASS | T23–T27 T43 T44 B04 B05 B17 B20 | Changed recipient, week, work, schedule or decision invalidates the old signature. | Post-send routing is a separate policy. | submission.py 126–147, views.py 568–590 |
| PB04-20 | Transaction feedback | PARTIAL | VERIFIED PASS | T18–T22 T46 T48 B06 | Rollback, exhausted locks and uncertain commit have distinct outcomes. No refresh after commit. | Connection loss is simulated. | submission.py 173–209, views.py 530–565 |

The completion brief records 16 of 20 earlier passes. The original line-by-line scoring sheet was unavailable for comparison. PB04-01 to PB04-20 are local identifiers. The Before column maps baseline tests and defect replays to these checks. It does not reproduce independent ratings. All 20 current checks passed in developer verification. An exact percentage change from the historical audit remains unverified. These results cover the local implementation. Independent acceptance, integration and production remain separate.

## Direct answers

1. All five reproduced issues now pass the defined technical retests. See the [correction report](Defect-Correction-Report.md).
2. All 286 original tests remain and pass.
3. Twenty-eight new Django tests were added, giving 314. Browser observations and repeated runs are separate.
4. Yes. PB04 events reject updates, deletion, inconsistent inserts and duplicates under the current single-cycle policy.
5. Yes. A recorded submission protects the parent row and its supporting work. Imported pending examples carry only a legacy marker.
6. Yes. The database comparison found no changed prior application rows.
7. The requested documentation, student guide, evidence and QA package are prepared. Signatures remain intentionally blank.
8. Technical development is complete for the current brief and tested configuration.
9. The local candidate is ready for a separate independent code review.
10. It is ready for human QA. No test has been signed for the tester.
11. It is ready to publish for review once authorised. The correction branch must be accounted for before merging.
12. Humans must review the decisions, perform QA, authorise publication and PR creation and later approve integration and Jira changes.
13. No. The whole backlog item cannot be declared 100% complete while review, QA and delivery remain outstanding.
14. PB05 planning can use this foundation. Hold implementation until the team accepts the submission boundary and agrees authorised correction and resubmission rules. No PB05 work was started.

## Separate assessments

- **Development** — 20/20 technical checks. The SQLite scope and current one-cycle policy apply.
- **Testing** — 314 automated passes, 21 browser observations. Real devices and human QA remain open.
- **Documentation** — Developer package prepared. The proposed Jira update and PR are drafts.
- **QA acceptance** — Pending independent technical review and completion of the manual cases.
- **GitHub integration** — Local history prepared. Push and PR each await authority. No merge.
- **Overall backlog** — Recommend Review/Testing, subject to the owner’s Jira approval. Done requires the team’s acceptance criteria, Definition of Done and integration evidence.

[Evidence index](../../README.md) · [Delivery drafts](Delivery-Drafts.md) · [QA record](../QA-Handover/QA-Sign-Off-Template.md)
