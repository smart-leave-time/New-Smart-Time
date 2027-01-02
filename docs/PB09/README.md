# PB-09 Leave Approval

Sprint 2 · [Jira MPMT-15](https://surge-global-team.atlassian.net/browse/MPMT-15) · built on PB-08

**Status:** provisional. The rules below are assumptions, not BA-approved.

## What it does

| Acceptance criterion | How it works |
| --- | --- |
| Manager sees hours, warnings, and team absences | **Leave requests** lists the team's requests. Each page shows the working days used, the balance before and after, the hours of each week, the PB-08 warnings, and approved or waiting leave of the team |
| Approval deducts leave once | The decision, the new status and the new balance are saved together. One request can have only one decision, also when two browser tabs save at the same moment |
| Rejection requires a reason and changes nothing | The employee sees the reason. The balance stays, and the dates can be requested again |

## Rules, to confirm with the BA

1. Only the employee's current manager can decide, as for timesheets.
2. A decision is final. The portal cannot cancel approved leave or return the days.
3. The leave rules are checked again on approval. If the balance is now too low, or the job type or balance is missing, the request can only be rejected.
4. PB-08 warnings never stop an approval. The warnings that the manager saw are saved with the decision.
5. If the figures or warnings changed after the page was opened, nothing is saved and the manager checks the new figures first.
6. Requests that are still **Pending validation** are listed but cannot be decided.

## Database

Migration `0022_pb09_leave_decision` adds the table `LeaveDecision` and three database guards: a decision cannot be changed or deleted, and a request becomes Approved or Rejected only with its decision.

## Code and tests

`portal/leave_approval.py` holds the rules. `portal/test_pb09_leave_approval.py` holds the tests.
