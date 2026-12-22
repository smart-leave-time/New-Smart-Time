# PB-04 test evidence

## Manual testing

**Nusaiba (QA)** manually tested all 15 cases for this feature. See the [Sprint 1 manual results](../../README.md#manual-qa).

## Browser run archive

**15 of 15 cases passed.** Test sheet: [QA-Test-Cases-PB-04-Submit-timesheet.xlsx](../Test-Cases/QA-Test-Cases-PB-04-Submit-timesheet.xlsx)

Run on 21 December 2026 in Google Chrome on a local test copy (code commit `5eebfa8`, sample data). An automated browser script (Claude AI) carried out the steps. The table and screenshots below document that run.

| Case | What was tested | Result | Actual outcome | Screenshots |
| --- | --- | --- | --- | --- |
| TC-01 | Open the review page | Pass | Send for review page opened. Confirmed 3.00, manual 1.25, total 4.25 and scheduled 40.00. All three items are listed. | [TC-01](PB-04-TC-01.jpg) |
| TC-02 | Warnings before sending | Pass | Warnings came for short week, 8 unconfirmed suggestions, Wednesday and Saturday. It says they do not stop sending. | [TC-02](PB-04-TC-02.jpg) |
| TC-03 | Send button names the manager | Pass | It says "Send 4.25 hours to your manager, Anu Silva". Back to the week returned to the Draft without sending. | [TC-03a](PB-04-TC-03a.jpg) · [TC-03b](PB-04-TC-03b.jpg) |
| TC-04 | Empty week cannot be sent | Pass | It says the week has no recorded hours so it cannot be sent. No Review and send button. | [TC-04](PB-04-TC-04.jpg) |
| TC-05 | Draft is private before sending | Pass | The 7 Dec week is not in the list. Still 2 pending, 10.00 hours. | [TC-05](PB-04-TC-05.jpg) |
| TC-06 | Other employee cannot open the review | Pass | E02 got "Access denied." Nothing about the E01 week was shown. | [TC-06](PB-04-TC-06.jpg) |
| TC-07 | Send the week | Pass | Message said it was sent to the manager for review. Status is Pending review, read-only, with date and time. | [TC-07](PB-04-TC-07.jpg) |
| TC-08 | Sent week cannot be changed | Pass | There are no buttons to change the week. Opening the review address again said it has already been sent. | [TC-08a](PB-04-TC-08a.jpg) · [TC-08b](PB-04-TC-08b.jpg) |
| TC-09 | Double click or Back does not send twice | Pass | Going back to the review page showed "has already been sent for review" and there was no send button. The manager list shows the week only once. Also double-clicked Send for review on the TS04 week and it was sent only once. | [TC-09a](PB-04-TC-09a.jpg) · [TC-09b](PB-04-TC-09b.jpg) |
| TC-10 | Employee dashboard after sending | Pass | The row shows 4.25 and Pending review. Pending review count went from 1 to 2. | [TC-10](PB-04-TC-10.jpg) |
| TC-11 | Manager sees the sent week | Pass | Pending timesheets 3 and hours 14.25. The new row of Ravi Perera is there with 4.25. | [TC-11](PB-04-TC-11.jpg) |
| TC-12 | Manager opens the details | Pass | Details opened with 4.25 hours and the sent date and time. | [TC-12](PB-04-TC-12.jpg) |
| TC-13 | Other manager cannot see it | Pass | It is not in the M02 list. The address gave "Access denied." | [TC-13a](PB-04-TC-13a.jpg) · [TC-13b](PB-04-TC-13b.jpg) |
| TC-14 | Week with earlier hours (TS04) | Pass | Review shows "Earlier work without daily dates 2.00 h" and total 2.00 h. After sending, M01 sees TS04 one time with 2.00 hours. | [TC-14a](PB-04-TC-14a.jpg) · [TC-14b](PB-04-TC-14b.jpg) |
| TC-15 | Sent week is kept after signing in again | Pass | Still Pending review with 4.25 hours and read-only. | [TC-15](PB-04-TC-15.jpg) |
