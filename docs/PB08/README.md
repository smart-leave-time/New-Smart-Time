# PB-08 Workload and Deadline Warnings

Sprint 2 · [Jira MPMT-14](https://surge-global-team.atlassian.net/browse/MPMT-14) · built on PB-07

**Status:** provisional. The rules below are assumptions, not BA-approved.

## What it does

| Acceptance criterion | How it works |
| --- | --- |
| Shows OK, Warning, or Blocked with reasons | One result for each request. The highest level found is shown, with every reason |
| Checks allocated hours, team absences, and deadlines | See the rules below |
| Both employee and manager see warnings; manager can still approve | The employee sees them before sending and on the request page. The manager sees the same result on the approval page (PB-09). No level stops sending or approving |

The result is calculated each time the page opens, so it follows the current plans. PB-09 saves the result that the manager saw with the decision.

## Rules, to confirm with the BA

| Check | Warning | Blocked |
| --- | --- | --- |
| Workload, for each week of the leave | The planned hours of active assignments are more than the hours left after this leave, other approved leave and holidays | Never |
| Team (everyone with the same manager) | A team member has approved leave at the same time | Everyone else who normally works that day is away |
| Deadline (end date of the employee's active projects) | The project ends within 7 days after the leave, or is delayed | The project ends during the leave |

1. Requests of other people that still wait for approval do not count as absences.
2. Morning leave and afternoon leave on the same day do not meet.
3. In a team of two, the second person's leave on the same day is always Blocked.
4. Without recorded working hours, the workload shows a Warning instead of OK.
5. Tasks have no due date in the portal, so the project end date is the deadline. The number of open tasks is shown with it.

## Try it

After the [setup](../../README.md), sign in as E02 and choose 26 February 2027. PR002 ends on 28 February, so a deadline Warning appears. Choose 26 February to 1 March and it is Blocked.

## Code and tests

`portal/leave_warnings.py` holds the rules. `portal/test_pb08_leave_warnings.py` holds the tests.
