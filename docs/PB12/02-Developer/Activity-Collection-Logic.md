# Activity collection logic

PB12 · Collect work activities and monitor project progress · Jira MPMT-57

Review owner: Sanjay, Developer · v2.0 · 19 December 2026

All of this is in `portal/activities.py`. The flow is drawn in the [Activity diagram](../01-Business-Analyst/Activity-Diagram.pdf), sheet 2.

## 1. Who can start a collection

| Starter | How | Projects | Recorded as |
| --- | --- | --- | --- |
| Schedule | `collect_project_activities --scheduled` every 15 minutes | All | `scheduled` |
| Operator | `collect_project_activities`, optionally `--project PR001` | All or one | `command` |
| Manager | Collect activity button | Own open project | `manager`, with the user |

All three call `collect_activities`. Opening a page never does.

## 2. Steps of one run

1. Read `pb12_data.json`. If the file is missing or not readable, the run fails.
2. Open a transaction and take the write lock.
3. Read all projects, employees, teams, environments and saved IDs once.
4. Check every record in the order of section 3.
5. Save each new activity and count every record in exactly one group.
6. Save the `CollectionRun` with its counts, then commit.

## 3. Order of the checks

The first reason that applies decides the group.

| Step | Commits and test runs (`file_activity`) | Group |
| ---: | --- | --- |
| 1 | Project ID does not exist | Unmatched |
| 2 | No environment with this project, type and exact name | Unmatched |
| 3 | Record or ID is not readable | Invalid |
| 4 | ID already saved for this environment | Already collected |
| 5 | Bad summary, time, test counts or missing employee | Invalid |
| 6 | Employee ID does not exist | Unmatched |
| 7 | Project is completed | Skipped |
| 8 | Employee is not on the team | Unmatched |
| 9 | Assignment is inactive | Skipped |
| 10 | Time is in the future | Skipped |

| Step | Meetings and Jira work (`pb02_activity`) | Group |
| ---: | --- | --- |
| 1 | Record is already linked | Already collected |
| 2 | No project, or more than one, has this name | Unmatched |
| 3 | Project has no Calendar or Jira environment | Unmatched |
| 4 | Project is completed | Skipped |
| 5 | Employee is not on the team | Unmatched |
| 6 | Assignment is inactive | Skipped |
| 7 | Meeting not accepted, or Jira record without hours and activity | Skipped |
| 8 | Meeting has not ended, or the day is in the future | Skipped |

Steps 7 and 8 are the same eligibility rules as `suggestions.py`. The test `test_same_eligibility_as_the_timesheet_suggestions` compares both results.

## 4. How duplicates are prevented

| Level | Method |
| --- | --- |
| In the run | `lookups.saved` holds every saved ID. A one-to-one link shows that a PB02 record is used |
| Between runs | The write lock makes the second run wait. It then reads the new IDs |
| In the database | `unique_source_activity` and the one-to-one links refuse a second row |

A test started four separate processes at the same moment. The result was 26 new records from one run, 0 from the other three, and four recorded runs.

## 5. How matching survives a rename

| Change | Commits and test runs | Meetings and Jira work |
| --- | --- | --- |
| Project renamed | No effect. The ID is used | Saved links stay. New records match only the current name (D-10) |
| Another project takes the old name | No effect | Saved links stay with the first project |
| Similar names, such as Portal and Portal 2 | No effect | Never match |
| Environment renamed | Refused once it has activity | Refused once it has activity |

## 6. Collection and timesheet suggestions

PB02 and PB12 both read `CalendarMeeting` and `JiraTaskActivity`. Neither calls the other, and neither needs the other to run first. PB12 does not import any timesheet model. It therefore cannot confirm, change, submit or approve hours.

The same record can appear as a worklog on the progress page and as a suggestion in the timesheet. This is not double counting, because the progress page shows hours **logged in Jira** and the timesheet holds hours **the employee confirmed**. The two totals are never added together.

## 7. What happens when a run fails

| Cause | Activity | Run history | User sees |
| --- | --- | --- | --- |
| File missing or damaged | Unchanged | Failed, with reason | Reason in the message and on the page |
| Database busy | Unchanged | Failed, if the database becomes free in time. Otherwise the log | "The database was busy. Nothing was saved." |
| Unexpected error | Unchanged | Failed, with the error type | "Unexpected error. Nothing was saved." |
| One bad record | Other records are saved | Successful, with the invalid count | The counts |

The command ends with an exit code other than 0 after a failed run, so Task Scheduler or cron can notice it.
