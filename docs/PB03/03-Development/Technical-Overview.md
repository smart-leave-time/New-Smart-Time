# PB-03 · Technical overview

**Smart Time and Leave Assistance · 15 December 2026 · Local developer build**

A signed-in employee reviews a week in My Timesheet. They can confirm a known duration, edit hours or project and explicitly confirm, reject a suggestion, or add a dated manual entry. Reloading the week preserves decisions. The dashboard reads the saved weekly amount.

## Follow one activity

1. E01 selects 7 December 2026. Load Week finds or creates a draft. Calendar MT01 suggests half an hour.
2. Confirm saves 0.50 in the same suggestion. Monday JT01 can be corrected from 3.00 to 2.50. JT02 can be rejected without entering hours.
3. Add 1.25 manual hours on Tuesday. The draft shows 4.25. The dashboard including Ravi’s two earlier sheets shows 12.25 in the isolated sample.
4. Return with a fresh login. Friday's JT01 stays separate. The saved decisions are read-only.

Read [architecture](Architecture-and-Technology.md), [implementation](Implementation-Notes.md), [rules](Business-Logic.md), [tests](../04-Testing/Developer-Test-Report.md) and [limits](Known-Limitations.md). No release, submission or manager approval is included. The local changes are required in addition to base `30a95b3`.
