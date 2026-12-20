# Demonstrating PB04

**PB04 · MPMT-10** · 18 December 2026 · Developer verification · QA pending

1. Start the [isolated demo](../04-Testing/QA-Handover/Test-Environment-Setup.md). Open two independent sessions. In the M01 session confirm TS01 and TS02 total 10.00 hours before sending.
2. As E01 select My Timesheet, choose 7 December 2026, then Load Week. Check zero recorded. Show that review is unavailable until work is recorded.
3. Confirm the 0.50 MT01 meeting. Edit Monday JT01 from 3.00 to 2.50 and save explicitly. Reject JT02. Select Add work and enter 8 December, Portal and 1.25 hours. Monday should show 3.00 and Tuesday 1.25.
4. Select Review and send. Read the 4.25 breakdown, recipient, shortfall and overload alerts aloud. Show the remaining Friday JT01 and explain why it is excluded. Return without sending, then reopen the review in a second window.
5. Choose Send for review in the first window. Use the second copy. Confirm the second attempt adds no second event. Reload and sign in again. Explain the local timestamp and why the edit controls are gone.
6. Refresh M01. Confirm three rows and a total of 14.25, then open the new 4.25 row. Copy its local detail URL into the M02 session and expect 403. Explain the current reporting-line filter.
7. In the same demo send TS04 from 23 November. Its earlier 2.00 hours make the new M01 total 16.25. A fresh demonstration of TS04 alone would instead show 12.00. Never substitute a manager total for one employee’s submitted amount.

## Questions to demonstrate

- Why does Friday stay separate? The source key includes the activity date.
- What blocks an old browser tab? A newly calculated version must match the old signature.
- Why do we need a transaction? The manager must never see a committed send without its event.
- Who can approve? Nobody in PB04. A manager may inspect the current pending list.

Use the [full study guide](PB04-Study-Guide.md) for source extracts, exercises and viva practice.
