# PB-01 · Centralized System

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

BA and Product Owner confirmation is pending. PB-06 captures leave requests. PB-07 checks entitlement using job type, leave balance, sample rules and public holidays. PB-09 deducts leave once on approval. These leave checks are outside PB-01. The code that stores job type, leave balance, leave rules and holidays is kept apart on the local branch `feature/pb07-leave-data`. It is not part of the Sprint 1 baseline and is not merged until the BA and the Product Owner confirm this scope.

[Editable Sprint 1 diagrams](../02-Design/PB01.drawio)
