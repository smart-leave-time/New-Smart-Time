# Access rules

PB12 · Collect work activities and monitor project progress · Jira MPMT-57

Review owner: Warun, Business Analyst · v2.6 · 19 December 2026

> **Status: built, and accepted by the BA for the MVP on 2 January 2027.** PB12 reuses the PB01 roles and the PB11 project ownership check. It adds no new role.

## Who can do what

| Action | Project's own manager | Other manager | Employee on the project | Signed out |
| --- | --- | --- | --- | --- |
| Open View progress | Yes | Access denied (403) | Access denied (403) | Sign-in page |
| Select Collect activity | Yes, if the project is open | Access denied (403) | Access denied (403) | Sign-in page |
| Collect on a completed project | Refused with a message | Access denied (403) | Access denied (403) | Sign-in page |
| Open My Projects and My Timesheet | No | No | Yes, unchanged | Sign-in page |

The **schedule** has no account. It runs as a command on the computer, never through a web page. Staff with Django admin rights can look up collected activity and runs but cannot add, change or delete them.

## What a manager sees on the progress page

| Information | Shown | Reason |
| --- | --- | --- |
| Tasks, completion and test results of own projects | Yes | AC02 |
| **Delayed** for own projects past their end date | Yes. In the project list, on the project page and on the progress page | AC03, D-12 decided by the BA on 2 January 2027 |
| Commits, Jira work, meetings and test runs of own projects | Yes | AC01 and AC02 |
| Work of the same employee on another manager's project | No | BR-16 |
| Meetings and Jira work without a certain project | No | They may be personal, or belong to another manager |
| Reasons why records were left out | Only as counts | A name or code could belong to another manager's team |
| Draft, pending or approved timesheets | No | AC03. The existing dashboard still lists submitted weeks |
| Timesheet suggestions, manual entries and draft totals | No | AC03 and BR-18 |

After an employee moves to another manager, the old manager keeps seeing the activity already collected for the old project, and nothing newer. The new manager does not see the old project. If a meeting or Jira record is corrected to another project later, the old project stops showing it, so its new title and hours stay private.

## How the rules are enforced

1. **The server decides.** Each request checks the role, then looks for the project among the manager's own projects. Hiding a button is never the only protection.
2. **The collection service checks it too.** It refuses a manager collection unless the user is the active manager of that project. If the project is completed while the request waits, nothing is saved and its manager reads that completed projects are read-only.
3. **Same answer for unknown and forbidden.** PR999 and another manager's PR003 return an identical page, so the progress address does not show which project IDs exist. **A manager can still find this out in another place.** The New project form of PB11 says "This project ID is already in use.", because each ID exists only once in the whole portal. The message shows no name, owner or content of the other project (finding R11).
4. **Viewing never changes business data.** Collecting needs a POST request with a CSRF token. Django itself may remove a message from the sign-in session after showing it.
5. **Private pages are not cached,** so the Back button after signing out does not show them.
6. **No timesheet queries.** An automated test records every database query of the progress page and fails if one touches a timesheet table.

## Checks for QA

| Check | Expected |
| --- | --- |
| M01 opens `/manager/projects/PR001/progress/` | 200 |
| M01 opens PR003, then PR999 | 403 twice, with identical pages |
| M02 opens PR001 | 403 |
| E01 opens PR001 | 403 |
| A signed-out visitor opens PR001 | Redirect to sign-in |
| E01 or M02 sends a POST to collect PR001 | 403 and no new records |
| M01 sends a GET to the collect address | 405 |
| M01 opens PR001 while E01 has a draft | No draft reference, hours or status on the page |
