# PB-01 · Centralized System

[Start studying](../05-Study-Materials/README.md) · [Quick revision PDF](../05-Study-Materials/00-Start-Here.pdf) · [Download the study pack](../05-Study-Materials/PB01-Study-Materials.zip)

**Smart Time and Leave Assistance | Sprint 1 | Sign-in and timesheet access**

As an employee or manager, I want to sign in with my own account so that I can see only the timesheets I’m allowed to open.

## User flow

1. Enter a user ID and password. The portal checks the account and reads its assigned role.
2. On success, open the employee dashboard or manager dashboard.
3. Select a timesheet. The portal checks access again before displaying the saved hours, week and status.
4. Sign out and return to the sign-in page.

## Acceptance criteria

| ID | Expected behaviour |
| --- | --- |
| AC-01 | Valid credentials start a session and open the dashboard for the saved role. |
| AC-02 | Employees can view their own timesheets, including drafts. They cannot open the manager page. |
| AC-03 | Managers see only timesheets marked Pending review from their direct reports. Each employee has one assigned manager. Managers have no personal timesheet in this demo. |
| AC-04 | Lists and direct links enforce the same rules. Signed-out visitors return to sign-in. Signed-in users without permission receive HTTP 403 with “Access denied.” and no record details. |
| AC-05 | A wrong password, unknown ID or blank field shows “Invalid user ID or password.” No session starts. |
| AC-06 | After sign-out and another sign-in, the same saved records appear once each with unchanged hours and statuses. |
| AC-07 | Signing out ends the session. Browser Back and saved links must not reveal private data. |

## Data and scope

Use Django authentication and one shared SQLite database for the demo. Set demo passwords privately. Load the five profiles and four timesheets in [Sample-Data.xlsx](Sample-Data.xlsx) using their stable IDs. Repeating the import must leave the counts unchanged.

PB-01 provides read-only access to existing records. Time entry, suggestions, submission and approval are separate features. Daily working hours stay in Sprint 1 for PB-02.

## Proposed Sprint 2 scope

BA and Product Owner confirmation is pending. PB-06 captures leave requests. PB-07 checks entitlement using job type, leave balance, sample rules and public holidays. PB-09 deducts leave once on approval. These leave checks are outside PB-01.

[Editable Sprint 1 diagrams](../02-Design/PB01.drawio)

## Demo check

Sign in as E01 and verify TS01 (6 hours) and TS04 (2 hours). Sign out and switch to M01. Verify TS01 and TS02 appear. Open the saved link for TS04 and confirm access is denied. Sign back in as E01 and verify both records remain unchanged.

## Supporting documents

- [Access rules](Access-Rules.pdf)
- [Use case diagram](../02-Design/Use-Case.pdf)
- [Activity diagram](../02-Design/Activity-Diagram.pdf)
- [Sequence diagram](../02-Design/Sequence-Diagram.pdf)
