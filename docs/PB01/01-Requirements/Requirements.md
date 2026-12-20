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

BA and Product Owner confirmation is pending. PB-06 captures leave requests. PB-07 checks entitlement using job type, leave balance, sample rules and public holidays. PB-09 deducts leave once on approval. These leave checks are outside PB-01. The code and the data for job type, leave balance, leave rules and holidays are on this branch, `feature/pb07-leave-data`, described in [Stored leave data](#stored-leave-data-sprint-2-provisional) below.

## Stored leave data (Sprint 2, provisional)

> **Sprint 2, provisional.** This text exists only on the branch `feature/pb07-leave-data`. The BA and the Product Owner have not confirmed that job type, leave balance, leave rules and holidays belong to this sprint. Do not merge it into `main` before they do.

The third criterion in *Product Backlog.xlsx* says: “Stores job type, leave balance, daily hours, leave rules, and holidays.” The seven criteria above did not cover it. On this branch the portal stores all five:

| Data | Where it is stored | Example |
| --- | --- | --- |
| Job type | Employee profile. Permanent, Consultant, Project-based or Other | E01 is Permanent |
| Leave balance | Employee profile, in days | E01 has 8 days |
| Daily working hours | One record for each employee and weekday, since PB-02 | E01 works 8 hours, Monday to Friday |
| Leave rules | Own table, one rule for each job type | Permanent: at most 5 working days per request |
| Holidays | Own table, one name for each date | 10 December 2026, Demo holiday A |

- The examples come from [PB02-Sample-Data.xlsx](../../PB02/01-Requirements/PB02-Sample-Data.xlsx). The workbook marks the rules as “Demo only” and asks Warun to confirm them. The portal therefore shows them in Django admin as **Sample value, to confirm**.
- An empty job type or leave balance means “not known yet”. The portal never guesses a value.
- Nothing is calculated from this data yet. Leave requests and the rule check are PB-06 and PB-07. Screens for HR are listed under “Not in MVP”.
- Employees and managers do not see the balance in the portal yet. In the backlog this is the first criterion of PB-07.

The open questions are in [Remaining BA decisions](../../Sprint-1-Review/Remaining-BA-Decisions.md).

[Editable Sprint 1 diagrams](../02-Design/PB01.drawio)
