# Business rules and open decisions

**PB04 · MPMT-10** · 18 December 2026 · Developer verification · QA pending

The current completion brief is the working baseline. T codes identify test methods in the [traceability workbook](Requirements-Traceability.xlsx). B codes identify the [automated browser observations](../04-Testing/Evidence/browser-verification.json).

| Rule | Purpose | Decision | PB04 check numbers | Evidence |
| --- | --- | --- | --- | --- |
| BR01 | Owner employee only | An employee submits only a personally owned week. | 01 02 | T49 B15 |
| BR02 | Draft or returned only | Pending and approved weeks cannot be submitted again. A returned week can be corrected and submitted again (PB-05). | 03 13 | T40 T42 |
| BR03 | No empty week | 0.00 remains Draft even on a direct request. | 06 | T31 B16 |
| BR04 | Short weeks | Warn about the shortfall and allow a positive week. | 07 | T34 B02 |
| BR05 | Daily warnings | Name the date, load and capacity before confirmation. Advisory only. | 08 | T30 B02 |
| BR06 | Opening work | Count earlier undated work once. Show it separately. | 05 10 | T33 B19 |
| BR07 | Unconfirmed work | Omit unconfirmed and rejected suggestions from recorded time. | 05 09 | T36 T39 |
| BR08 | Outstanding items | Show the outstanding count and any missing amounts. | 09 | T39 B02 |
| BR09 | Send time | Save one instant for the update and event. Display in Sri Lanka time. | 13 18 | T41 B11 |
| BR10 | Retry | One event per pending cycle, including another tab. | 14 | T40 T52 B08 |
| BR11 | Manager submission | A manager cannot send for a report. | 01 02 | T49 |
| BR12 | Recipient | Only the current responsible manager can see the pending week in their queue. | 16 19 | T38 B14 |
| BR13 | State | A valid send moves Draft to Pending review. | 13 | T41 B07 |
| BR14 | Lock | Protect sent parent, entries and evidence in storage as well as pages. | 15 17 18 | T05 T09 T14 T42 |
| BR15 | No automatic decision | Send ends at Pending review. | 13 | T41 |
| BR16 | Admin | Display the event and breakdown. Reject admin writes. | 15 | T45 |
| BR17 | Totals | Block a mismatch without correcting the stored value. | 11 | T35 |
| BR18 | Legacy records | Preserve pending imports with no invented event. Draft and legacy display differ. | 10 18 | T15 T37 |

## Interpretation

Opening work plus confirmed final amounts plus manual entries yields the recorded total. For E01 the calculation is 0 + 0.50 + 2.50 + 1.25 = **4.25 hours**. The original 3.00 Jira hours have a final value of 2.50. Rejected JT02 and Friday's unconfirmed JT01 contribute zero. A 40-hour schedule produces a 35.75 shortfall. It never pads the recorded amount. Daily recorded and remaining suggested work are checked separately.

## Unresolved policy

| Decision for business owner | Current behaviour preserved | Limit or test |
| --- | --- | --- |
| Missing schedules | Warn and allow otherwise valid work. Name missing weekdays with activity if a schedule is partial. | T29 T32 |
| Current week | A positive draft can be sent before Sunday. | Controlled example with 4.00 hours. No cutoff rule was introduced. |
| Future week | A future draft can be sent if positive and consistent. | Isolated 11 January 2027 week at 2.00. Verify with M14. |
| Manager changes after submission | The pending queue follows the current reporting line. History stores sender, time and total. | Do not infer a snapshot of the original reviewer. The BA decided on 2 January 2027 that the current manager approves (M13). |
| Historical exceptions | Legacy weeks have no invented event. Discrepancies are reported and require authorised investigation. | No self-service override, repair or reopening procedure was introduced. |
