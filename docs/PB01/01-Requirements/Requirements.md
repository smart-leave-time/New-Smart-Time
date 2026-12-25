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
| AC-08 | **Sprint 1 fix, added December 2026.** Five wrong passwords for one user ID lock sign-in for that ID for 15 minutes, at the sign-in page and at `/admin/login/`. During the lock even the correct password is refused. The message is the same for an ID that exists and one that does not: “Too many failed sign-in attempts. Try again in 15 minutes.” A successful sign-in, the end of a lock, or 15 minutes without a wrong password starts the count again. Tries during a lock do not extend it. Blank fields are not counted. |
| AC-09 | **Added 25 December 2026, BA to confirm.** A signed-in employee or manager changes their own password from the page header. The current password is required, and a wrong one counts as a failed sign-in (AC-08). The user stays signed in; their other browsers are signed out. |
| AC-10 | **Added 25 December 2026, BA to confirm.** “Forgot your password?” sends a link to the email address of the account. The link works once, for one hour. The answer is the same for every user ID. An account without an email address, or a portal without a mail server, needs the administrator. A successful reset ends a sign-in lock. |

AC-01 to AC-07 are the original Sprint 1 criteria. AC-08 to AC-10 are fixes that were added in December 2026. The Sprint 1 diagrams do not show them yet. Where AC-05 describes a wrong password, it applies until the ID is locked.

## Data and scope

Use Django authentication and one shared SQLite database for the demo. Set demo passwords privately. Load the five profiles and four timesheets in [Sample-Data.xlsx](Sample-Data.xlsx) using their stable IDs. Repeating the import must leave the counts unchanged.

PB-01 provides read-only access to existing records. Time entry, suggestions, submission and approval are separate features. Daily working hours stay in Sprint 1 for PB-02.

## Proposed Sprint 2 scope

BA and Product Owner confirmation is pending. PB-06 captures leave requests. PB-07 checks entitlement using job type, leave balance, sample rules and public holidays. PB-09 deducts leave once on approval. These leave checks are outside PB-01. The code that stores job type, leave balance, leave rules and holidays is kept apart on the local branch `feature/pb07-leave-data`. It is not part of the Sprint 1 baseline and is not merged until the BA and the Product Owner confirm this scope.

[Diagrams](../Diagrams/)
