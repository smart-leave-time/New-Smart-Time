# PB-02 test evidence

## Manual testing

**Nusaiba (QA)** manually tested all 15 cases for this feature. See the [Sprint 1 manual results](../../README.md#manual-qa).

## Browser run archive

**15 of 15 cases passed.** Test sheet: [QA-Test-Cases-PB-02-Timesheet-suggestions.xlsx](../Test-Cases/QA-Test-Cases-PB-02-Timesheet-suggestions.xlsx)

Run on 21 December 2026 in Google Chrome on a local test copy (code commit `5eebfa8`, sample data). An automated browser script (Claude AI) carried out the steps. The table and screenshots below document that run.

| Case | What was tested | Result | Actual outcome | Screenshots |
| --- | --- | --- | --- | --- |
| TC-01 | My Timesheet opens on the current week | Pass | Current week 21 to 27 Dec 2026 was shown with the date box and buttons. It says "No timesheet for this week". | [TC-01](PB-02-TC-01.jpg) |
| TC-02 | Load a week with activity | Pass | Week 7 to 13 Dec opened as Draft with reference TSC567A2BFE4734FA3. 11 unconfirmed suggestions, 17.00 suggested hours, 4 need hours, recorded 0.00. | [TC-02](PB-02-TC-02.jpg) |
| TC-03 | Any day loads the same week | Pass | Same week and same reference opened. Still 11 suggestions. | [TC-03](PB-02-TC-03.jpg) |
| TC-04 | Source of each suggestion | Pass | Monday rows show the source: MT01 0.50 h Estimated, JT01 3.00 h Logged, JT02 Hours required with "No worklog". | [TC-04](PB-02-TC-04.jpg) |
| TC-05 | Records that must be left out | Pass | No Thursday 10 December section. Team catch-up, Training, Optional sync and Export report are not in the list. | [TC-05](PB-02-TC-05.jpg) |
| TC-06 | Overlapping meetings | Pass | MT02 and MT03 both show "Overlapping meetings" and Hours required. Only Edit and Reject are there, no Confirm. | [TC-06](PB-02-TC-06.jpg) |
| TC-07 | Day over working hours | Pass | Wednesday shows 9.00 hours with capacity 8.00 and Saturday shows 1.00 with capacity 0.00. Both say over capacity by 1.00 h. | [TC-07](PB-02-TC-07.jpg) |
| TC-08 | Same Jira task on two days | Pass | JT01 shows two times, 3.00 h on Monday and 1.50 h on Friday. | [TC-08](PB-02-TC-08.jpg) |
| TC-09 | Hours required for missing worklog | Pass | JT10 on Sunday has no hours. It shows Hours required and "No worklog". | [TC-09](PB-02-TC-09.jpg) |
| TC-10 | Another employee sees only their own suggestions | Pass | E02 got only 3 suggestions: JT09, MT09 and JT06. Nothing from E01. | [TC-10](PB-02-TC-10.jpg) |
| TC-11 | Loading again does not add copies | Pass | Loaded again and still 11 suggestions and 17.00 hours. No duplicates. | [TC-11](PB-02-TC-11.jpg) |
| TC-12 | Previous and Next Week | Pass | Next Week showed 14 to 20 Dec. Previous Week came back to 7 to 13 Dec. | [TC-12a](PB-02-TC-12a.jpg) · [TC-12b](PB-02-TC-12b.jpg) |
| TC-13 | Week with no activity | Pass | Draft opened with 0 suggestions and 0.00 hours. | [TC-13](PB-02-TC-13.jpg) |
| TC-14 | Sent week shows no suggestions | Pass | It says "TS01 is waiting for manager review." and it is read-only with 6.00 hours. | [TC-14](PB-02-TC-14.jpg) |
| TC-15 | Manager cannot open My Timesheet | Pass | Manager got "Access denied." | [TC-15](PB-02-TC-15.jpg) |
