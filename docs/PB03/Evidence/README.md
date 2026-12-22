# PB-03 test evidence

## Manual testing

**Nusaiba (QA)** manually tested all 16 cases for this feature. See the [Sprint 1 manual results](../../README.md#manual-qa).

## Browser run archive

**15 of 16 cases passed.** Test sheet: [QA-Test-Cases-PB-03-Confirm-or-add-hours.xlsx](../Test-Cases/QA-Test-Cases-PB-03-Confirm-or-add-hours.xlsx)

Run on 21 December 2026 in Google Chrome on a local test copy (code commit `5eebfa8`, sample data). An automated browser script (Claude AI) carried out the steps. The table and screenshots below document that run.

| Case | What was tested | Result | Actual outcome | Screenshots |
| --- | --- | --- | --- | --- |
| TC-01 | Confirm a suggestion | Pass | "Suggestion confirmed." MT01 is now Confirmed. Recorded hours 0.50 and Monday 0.50 h. | [TC-01](PB-03-TC-01.jpg) |
| TC-02 | Edit with zero hours is refused | Pass | Error "Enter hours greater than zero." Nothing saved, recorded hours still 0.50. | [TC-02](PB-03-TC-02.jpg) |
| TC-03 | Edit and confirm | Pass | "Suggestion confirmed." Recorded hours 3.00 and Monday 3.00 h. | [TC-03](PB-03-TC-03.jpg) |
| TC-04 | Project list in the form | Pass | Drop-down has only Choose a project, Internal and Portal. Cancel closed the form. | [TC-04](PB-03-TC-04.jpg) |
| TC-05 | Reject a suggestion | Pass | "Suggestion rejected." JT02 shows Rejected. Recorded hours still 3.00. | [TC-05](PB-03-TC-05.jpg) |
| TC-06 | Decisions are final | Pass | MT01, JT01 and JT02 have no buttons now. In the old tab it showed "This suggestion has already been reviewed." | [TC-06a](PB-03-TC-06a.jpg) · [TC-06b](PB-03-TC-06b.jpg) |
| TC-07 | Hours required cannot be confirmed directly | Pass | MT02 has only Edit and Reject. The page says Confirm and Reject are final. | [TC-07](PB-03-TC-07.jpg) |
| TC-08 | Weekly limit of 168 hours | Pass | Error "This would exceed the weekly limit of 168 hours." Nothing saved. | [TC-08](PB-03-TC-08.jpg) |
| TC-09 | Manual entry outside the week | Pass | Error "Choose a date inside the selected week." Nothing saved. | [TC-09](PB-03-TC-09.jpg) |
| TC-10 | Manual entry without a project | Pass | Error "This field is required." under Project. Nothing saved. | [TC-10](PB-03-TC-10.jpg) |
| TC-11 | Manual entry with 0 or negative hours | Pass | With -1 the error was "Enter hours greater than zero." With 0 the same error came. Nothing saved. | [TC-11a](PB-03-TC-11a.jpg) · [TC-11b](PB-03-TC-11b.jpg) |
| TC-12 | Add a manual entry | Pass | "Manual entry saved." Recorded hours 4.25 and Tuesday 1.25 h. | [TC-12](PB-03-TC-12.jpg) |
| TC-13 | Same form saved twice | **Fail** | Pressed Back and clicked Save entry again. A second 1.25 h entry was saved and Recorded hours became 5.50. It should stay 4.25. On a new copy, double-clicked Save entry. Only one entry was saved and it stayed 4.25. | [TC-13a](PB-03-TC-13a.jpg) · [TC-13b](PB-03-TC-13b.jpg) |
| TC-14 | Summary after the decisions | Pass | Unconfirmed 8, suggested 13.50, 3 need hours and recorded 4.25. Monday 3.00 h and Tuesday 1.25 h. | [TC-14](PB-03-TC-14.jpg) |
| TC-15 | Work is kept after signing in again | Pass | After signing in again all decisions and 4.25 hours are still there. Still Draft. | [TC-15](PB-03-TC-15.jpg) |
| TC-16 | Manager cannot see the draft | Pass | The draft of E01 is not in the list. Still 2 pending and 10.00 hours. | [TC-16](PB-03-TC-16.jpg) |
