# PB04 implementation notes

**PB04 · MPMT-10** · 18 December 2026 · Developer verification · QA pending

## Current status

Developer-verified on 17–18 December. The corrected application is committed locally through `08a996e`. Migration 0007 was already present in the development database before this correction. Migration 0008 was rehearsed, applied and verified. No human QA or external approval is claimed.

## Employee and manager outcomes

For E01, choose 7–13 December, confirm MT01, explicitly save Monday JT01 at 2.50, reject JT02 and add 1.25 Portal hours on Tuesday. Review shows 3.00 confirmed, 1.25 manual, 4.25 recorded and 40.00 scheduled. Short and daily warnings allow submission. The missing-time count reflects the fixture date. The employee sees a locked week and local timestamp. M01 sees one additional pending record and M02 cannot open it.

## Changes since the first implementation

| Issue | Earlier behaviour | Correction | Evidence |
| --- | --- | --- | --- |
| D01 | TS04 went from 2.00 to 3.00 by save and to 7.00 by update. Resetting status reopened work. | Check model saves and use SQLite guards against updates, deletes, replacement and account changes. | T05 T07 T13 T14 T16 T17 |
| D02 | Deleting a send left no evidence. Another employee’s 8.00 event and a draft bulk insert were accepted. | Verify event identity, time, status, components and uniqueness on insert. Block deletion and report discrepancies. Preserve 0007 update guard. | T01–T04 T06 T08–T12 T15 T50 |
| D03 | After an M01 to M02 switch or a week change the old form still sent. | Sign owner, recipient, week and all material review fields. Read fresh values transactionally. | T23–T28 T43 T44 B04 B17 |
| D04 | Simulated database errors gave 500 on rollback and after a successful write. | Remove the refresh. Bound lock retries, log categories, roll back failed writes and give neutral guidance when acknowledgement is lost. | T18–T22 T46 T48 B06 |
| D05 | At 375 px Dashboard, Timesheet and Projects broke inside words. | Allow breaks at spaces, reduce gaps, hide redundant icons at tight widths and retain keyboard links. | B03 and six matched widths |

Opening a summary reads a consistent database snapshot. A POST uses the signed version, an authenticated user and a server-side reference lookup. The single event uses the same timestamp as the pending state. No post-commit refresh can report a false failure. A lost acknowledgement is handled neutrally. A mismatch is reported, never silently overwritten.

## Evidence and limitations

The first iteration ran 286 tests. The corrected version ran 314 including all original names. The original [desktop review](../04-Testing/Evidence/pb04-review-1366.png), [mobile review](../04-Testing/Evidence/pb04-review-375.png) and [sent week](../04-Testing/Evidence/pb04-sent-1366.png) remain as historical captures. The mobile example used E03. Use the [matched E01 before](../04-Testing/Evidence/before-review-375.png) and [after](../04-Testing/Evidence/after-review-375.png) for the D05 comparison.

[Technical overview](Technical-Overview.md) · [All business rules](../01-Requirements/Business-Rules.md) · [Storage safeguards](Database-Changes.md) · [Test report](../04-Testing/Developer-Test-Report.md) · [Outstanding decisions](Known-Limitations.md)

Approval, return and resending remain PB05 scope. No historical approval time was invented.
