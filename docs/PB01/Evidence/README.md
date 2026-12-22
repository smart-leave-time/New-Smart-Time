# PB-01 test evidence

## Manual testing

**Nusaiba (QA)** manually tested all 22 cases for this feature. See the [Sprint 1 manual results](../../README.md#manual-qa).

## Browser run archive

**22 of 22 cases passed.** Test sheet: [QA-Test-Cases-PB-01-Sign-in-and-dashboards.xlsx](../Test-Cases/QA-Test-Cases-PB-01-Sign-in-and-dashboards.xlsx)

Run on 21 December 2026 in Google Chrome on a local test copy (code commit `5eebfa8`, sample data). An automated browser script (Claude AI) carried out the steps. The table and screenshots below document that run.

| Case | What was tested | Result | Actual outcome | Screenshots |
| --- | --- | --- | --- | --- |
| TC-01 | Sign-in page opens | Pass | Sign in page opened. The page shows the system name, User ID box, Password box, Show button and Sign in button. | [TC-01](PB-01-TC-01.jpg) |
| TC-02 | Employee signs in | Pass | Signed in and employee dashboard opened with "Welcome, Ravi Perera". Header shows Employee · E01 and the menu items are correct. | [TC-02](PB-01-TC-02.jpg) |
| TC-03 | Manager signs in | Pass | Manager dashboard opened with "Welcome, Anu Silva". Menu has Dashboard, Projects and Sign out. | [TC-03](PB-01-TC-03.jpg) |
| TC-04 | Show and hide the password | Pass | After clicking Show the password was readable and the button changed to Hide. After clicking Hide it was hidden again. | [TC-04a](PB-01-TC-04a.jpg) · [TC-04b](PB-01-TC-04b.jpg) |
| TC-05 | Wrong password | Pass | It showed "Invalid user ID or password." and stayed on the sign in page. | [TC-05](PB-01-TC-05.jpg) |
| TC-06 | Unknown user ID | Pass | Same error message came. It did not say the user does not exist. | [TC-06](PB-01-TC-06.jpg) |
| TC-07 | Empty fields | Pass | It showed "Invalid user ID or password." Nobody was signed in. | [TC-07](PB-01-TC-07.jpg) |
| TC-08 | Account with no portal role | Pass | Admin account was not allowed. Same "Invalid user ID or password." message was shown. | [TC-08](PB-01-TC-08.jpg) |
| TC-09 | Employee dashboard shows own timesheets only | Pass | Total recorded hours 8.00, timesheets 2, pending 1, drafts 1. Only TS01 and TS04 are in the table. | [TC-09](PB-01-TC-09.jpg) |
| TC-10 | Second employee sees only own timesheet | Pass | E02 can see only TS02 with 4.00 hours. | [TC-10](PB-01-TC-10.jpg) |
| TC-11 | Manager sees own team's pending sheets | Pass | Pending timesheets 2, hours 10.00, employees 2. Only TS01 and TS02 are listed. TS03 and TS04 are not there. | [TC-11](PB-01-TC-11.jpg) |
| TC-12 | Second manager sees only their team | Pass | M02 can see only TS03 of Dev Costa. Pending 1, 7.00 hours. | [TC-12](PB-01-TC-12.jpg) |
| TC-13 | Open timesheet details | Pass | TS01 details opened with 6.00 hours. Sent for review says "Not recorded". Return to dashboard link worked. | [TC-13a](PB-01-TC-13a.jpg) · [TC-13b](PB-01-TC-13b.jpg) |
| TC-14 | Manager opens a team member's sheet | Pass | Manager opened TS01 and saw the same details (Ravi Perera, 6.00 hours). | [TC-14](PB-01-TC-14.jpg) |
| TC-15 | Employee opens another employee's sheet | Pass | "Access denied." page was shown. No details of TS02. | [TC-15](PB-01-TC-15.jpg) |
| TC-16 | Manager opens another team's sheet | Pass | "Access denied." page was shown. No details of TS01. | [TC-16](PB-01-TC-16.jpg) |
| TC-17 | Manager cannot open a draft | Pass | "Access denied." The manager cannot open the draft. | [TC-17](PB-01-TC-17.jpg) |
| TC-18 | Wrong role opens a dashboard | Pass | E01 opening /manager/ got "Access denied." M01 opening /employee/ also got "Access denied." | [TC-18a](PB-01-TC-18a.jpg) · [TC-18b](PB-01-TC-18b.jpg) |
| TC-19 | Signed-out visit | Pass | It went to the sign in page. No private data was shown. | [TC-19](PB-01-TC-19.jpg) |
| TC-20 | Already signed in | Pass | It went straight to the employee dashboard. | [TC-20](PB-01-TC-20.jpg) |
| TC-21 | Sign out and press Back | Pass | After Sign out the sign in page opened. After Back and refresh it was still the sign in page, no dashboard data. | [TC-21a](PB-01-TC-21a.jpg) · [TC-21b](PB-01-TC-21b.jpg) |
| TC-22 | Records are kept after signing in again | Pass | Signed in again and the same two timesheets and 8.00 hours are there. | [TC-22](PB-01-TC-22.jpg) |
