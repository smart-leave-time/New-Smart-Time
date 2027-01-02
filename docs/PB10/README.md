# PB-10 Calendar and Timesheet Sync

Sprint 2 · [Jira MPMT-16](https://surge-global-team.atlassian.net/browse/MPMT-16) · built on PB-09

**Status:** provisional. The rules below are assumptions, not BA-approved.

## What it does

| Acceptance criterion | How it works |
| --- | --- |
| Approved leave auto-adds to the timesheet and team calendar | The approval saves one `LeaveDay` for each working day. The week page, the send page, the saved sheet and the calendar all read it. Nobody enters it again |
| Existing hours on that day are flagged to check | A day with leave and recorded work shows a note to the employee and to the manager. Hours are never removed |
| Calendar shows team availability, including half days | **Team Calendar** shows one week: Available, On leave, Morning off, Afternoon off, Holiday or Not working, and how many people are available each day |

## Rules, to confirm with the BA

1. Leave hours are the scheduled hours of the day, or half of them for a half day. They are shown beside recorded work and are not added to it.
2. Any recorded work on a leave day is flagged, also on a half day, because the portal does not know the time of the work.
3. Leave lowers the hours expected in the week, so a week with leave is not reported as short.
4. Leave also appears on weeks that are already sent or approved. Those weeks stay locked.
5. A week with leave and no work still cannot be sent, because it has 0.00 recorded hours (PB-04 rule).
6. The calendar shows only approved leave. Employees see everyone with the same manager.

The calendar is the one inside the portal. It is not connected to Google Calendar or Outlook.

## Database

Migration `0023_pb10_leave_days` adds the table `LeaveDay` and three database guards: a leave day needs approved leave, and it cannot be changed or deleted.

## Try the whole Sprint 2 flow

After the [setup](../../README.md):

1. As E01 open **Leave**, type `next Tuesday off` and select **Continue**. Read the warnings and send the request.
2. As M01 open **Leave requests**, open the request, choose **Approve** and save. The balance goes from 8 to 7 days.
3. As E01 open **My Timesheet** for that week. The leave is there. Select **Load Week** and add work on the same day to see the note.
4. As E02 open **Team Calendar** for that week. E01 is shown as On leave.

## Code and tests

`portal/leave_calendar.py` holds the rules. `portal/test_pb10_leave_sync.py` holds the tests.
