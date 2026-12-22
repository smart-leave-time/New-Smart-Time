# PB-05 test evidence

## Manual testing

**Nusaiba (QA)** manually tested all 25 cases for this feature. See the [Sprint 1 manual results](../../README.md#manual-qa).

## Browser run archive

**25 of 25 cases passed.** Test sheet: [QA-Test-Cases-PB-05-Approve-or-return.xlsx](../Test-Cases/QA-Test-Cases-PB-05-Approve-or-return.xlsx)

Run on 21 December 2026 in Google Chrome on a local test copy (code commit `5eebfa8`, sample data). An automated browser script (Claude AI) carried out the steps. The table and screenshots below document that run.

| Case | What was tested | Result | Actual outcome | Screenshots |
| --- | --- | --- | --- | --- |
| TC-01 | Manager sees the submitted week | Pass | Pending 4, hours 16.25, employees 2 and approved hours 0.00. The E01 week shows 4.25 Pending review. | [TC-01](PB-05-TC-01.jpg) |
| TC-02 | Manager opens the review page | Pass | Review page opened with 4.25 hours, the entries, warnings and the decision form. Submission 1 says "Awaiting manager decision." | [TC-02](PB-05-TC-02.jpg) |
| TC-03 | Return without a reason | Pass | Empty reason gave "Check your decision." and "Enter a correction reason." Only spaces gave the same error. Still Pending review. | [TC-03a](PB-05-TC-03a.jpg) · [TC-03b](PB-05-TC-03b.jpg) |
| TC-04 | Decision without the confirm box | Pass | "This field is required." came at the confirm box. Still Pending review. | [TC-04](PB-05-TC-04.jpg) |
| TC-05 | Imported week cannot be decided | Pass | It says this imported timesheet cannot be approved or returned. No decision form. | [TC-05](PB-05-TC-05.jpg) |
| TC-06 | Other manager cannot review | Pass | M02 got "Access denied." | [TC-06](PB-05-TC-06.jpg) |
| TC-07 | Employee cannot approve | Pass | Shows Pending review. No Manager review part and no Save decision button for the employee. | [TC-07](PB-05-TC-07.jpg) |
| TC-08 | Return with a reason | Pass | It showed "Needs correction." and the week left the list. Pending 3 and hours 12.00. | [TC-08](PB-05-TC-08.jpg) |
| TC-09 | Returned week is closed for the manager | Pass | "Access denied." The manager cannot open the returned week. | [TC-09](PB-05-TC-09.jpg) |
| TC-10 | Employee sees Needs correction | Pass | The week shows 4.25 and Needs correction. Approved hours 0.00. | [TC-10](PB-05-TC-10.jpg) |
| TC-11 | Employee reads the reason | Pass | The reason can be read from Anu Silva. The link Open week for correction is there. | [TC-11](PB-05-TC-11.jpg) |
| TC-12 | Returned week can be changed | Pass | Week opened as Needs correction with Reopen buttons and Correct or remove link. | [TC-12](PB-05-TC-12.jpg) |
| TC-13 | Correct an entry with 0 hours | Pass | Error "Enter hours greater than zero." Nothing saved. | [TC-13](PB-05-TC-13.jpg) |
| TC-14 | Correct a manual entry | Pass | "Manual entry corrected." Tuesday is 2.00 h and recorded hours 5.00. | [TC-14](PB-05-TC-14.jpg) |
| TC-15 | Reopen a rejected suggestion | Pass | "Suggestion reopened." JT02 is back in the Suggestions list. Recorded hours still 5.00. | [TC-15](PB-05-TC-15.jpg) |
| TC-16 | Confirm the reopened suggestion | Pass | "Suggestion confirmed." Monday 4.00 h and recorded hours 6.00. | [TC-16](PB-05-TC-16.jpg) |
| TC-17 | Add and remove an entry | Pass | Added 1 h and recorded hours became 7.00. Removed it and it went back to 6.00. | [TC-17a](PB-05-TC-17a.jpg) · [TC-17b](PB-05-TC-17b.jpg) |
| TC-18 | Check the corrected week | Pass | Resubmit page shows confirmed 4.00, manual 2.00 and total 6.00 with the Resubmit for review button. | [TC-18](PB-05-TC-18.jpg) |
| TC-19 | Resubmit the week | Pass | Sent again. Pending review, 6.00 hours, read-only. No edit buttons. | [TC-19](PB-05-TC-19.jpg) |
| TC-20 | Manager sees the new version | Pass | Pending 4 and hours 18.00. History shows Submission 1 (4.25 h, returned with reason) and Submission 2 (6.00 h, waiting). | [TC-20a](PB-05-TC-20a.jpg) · [TC-20b](PB-05-TC-20b.jpg) |
| TC-21 | Approve the week | Pass | "Approved." Pending 3, hours 12.00 and approved hours 6.00. | [TC-21](PB-05-TC-21.jpg) |
| TC-22 | Old page cannot decide again | Pass | The old tab gave "Access denied." Approved hours still 6.00. | [TC-22a](PB-05-TC-22a.jpg) · [TC-22b](PB-05-TC-22b.jpg) |
| TC-23 | Employee sees the approved week | Pass | Dashboard shows 6.00 Approved and approved hours 6.00. Week page says it has been approved and is read-only. | [TC-23a](PB-05-TC-23a.jpg) · [TC-23b](PB-05-TC-23b.jpg) |
| TC-24 | Approved hours add up | Pass | "TS04: Approved." Approved hours 8.00, pending 2 and hours 10.00. | [TC-24](PB-05-TC-24.jpg) |
| TC-25 | Approved hours stay private | Pass | E02 has approved hours 0.00. M02 also has 0.00. Nothing about E01 is shown. | [TC-25a](PB-05-TC-25a.jpg) · [TC-25b](PB-05-TC-25b.jpg) |
