# Twenty development checks

**PB04 · MPMT-10** · 18 December 2026 · Developer verification · QA pending

The completion brief records 16 of 20 earlier passes. The original line-by-line scoring sheet was unavailable for comparison. PB04-01 to PB04-20 are local identifiers. The Before column maps baseline tests and defect replays to these checks. It does not reproduce independent ratings. All 20 current checks passed in developer verification. An exact percentage change from the historical audit remains unverified. The D05 mobile correction is an additional check across all six widths. It does not create a twenty-first scored requirement.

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

All 20 technical checks passed in developer verification. In particular, check 18 applies to valid PB04 events through the supported application and guarded database operations. A database administrator can change schema or restore external data. Run diagnostics after an import. Check 20 uses injected faults and does not certify all network failure modes.

[Excel matrix](Requirements-Traceability.xlsx) · [Test execution](../04-Testing/Developer-Test-Report.md) · [QA acceptance](../04-Testing/QA-Handover/Acceptance-Criteria.md)
