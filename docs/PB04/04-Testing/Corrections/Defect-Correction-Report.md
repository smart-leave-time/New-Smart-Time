# Five reproduced issues and corrections

**PB04 · MPMT-10** · 18 December 2026 · Developer verification · QA pending

All five are developer-verified. QA retest remains open. The [register](Updated-Defect-Register.xlsx) separates those statuses. [Replay observations](../Evidence/defect-replay.txt) use controlled data.

## PB04-D01 · HIGH · Submitted parent could change

TS04 went from 2.00 to 3.00 by save and to 7.00 by update. Resetting status reopened work. A reviewer could see unsupported hours.

**Correction** — Check model saves and use SQLite guards against updates, deletes, replacement and account changes. See `portal/models.py 94–108 and migration 0008`.

**Verification** — T05 T07 T13 T14 T16 T17. Reopen the manager detail after refused model and bulk changes. It must stay at 2.00.

## PB04-D02 · HIGH · History could be erased or inconsistent

Deleting a send left no evidence. Another employee’s 8.00 event and a draft bulk insert were accepted. The sender and submitted amount could be unreliable.

**Correction** — Verify event identity, time, status, components and uniqueness on insert. Block deletion and report discrepancies. Preserve 0007 update guard. See `portal/models.py 362–409, migration 0008 and check_records.py`.

**Verification** — T01–T04 T06 T08–T12 T15 T50. Use a disposable DB. Repeat the invalid writes. Corrupt fixtures must yield a nonzero diagnostic.

## PB04-D03 · MEDIUM · Old recipient or week accepted

After an M01 to M02 switch or a week change the old form still sent. A different recipient could see work never confirmed for them.

**Correction** — Sign owner, recipient, week and all material review fields. Read fresh values transactionally. See `portal/submission.py 126–147 and views.py 568–590`.

**Verification** — T23–T28 T43 T44 B04 B17. Change manager or Monday before POST. Require a fresh confirmation. No event from the old form.

## PB04-D04 · MEDIUM · Failure feedback could be wrong

Simulated database errors gave 500 on rollback and after a successful write. An employee might repeat an already completed action.

**Correction** — Remove the refresh. Bound lock retries, log categories, roll back failed writes and give neutral guidance when acknowledgement is lost. See `portal/submission.py 173–209 and views.py 530–565`.

**Verification** — T18–T22 T46 T48 B06. Simulate a failed insert and lost acknowledgement. Reopening the week must show the saved state.

## PB04-D05 · LOW · Navigation split words

At 375 px Dashboard, Timesheet and Projects broke inside words. Small-screen navigation was hard to read.

**Correction** — Allow breaks at spaces, reduce gaps, hide redundant icons at tight widths and retain keyboard links. See `portal/static/portal/portal.css 434–445`.

**Verification** — B03 and six matched widths. Inspect 320 to 1366 px. Use Tab and Shift+Tab. Check intact words, targets and sign-out.

## Evidence boundary

The D04 failures were injected, including a lost acknowledgement after both writes. The status page instructs the employee to check before retrying. D05 is supported by the [before view](../Evidence/before-review-375.png), [after view](../Evidence/after-review-375.png), [initial measurements](../Evidence/before-navigation.json) and [corrected measurements](../Evidence/browser-verification.json). The original header split words at 320, 375 and 390. The paired review captures use E01. Test device hardware remains unverified.
