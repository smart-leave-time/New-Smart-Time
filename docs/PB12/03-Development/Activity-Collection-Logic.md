# Activity collection logic

PB12 · Collect work activities and monitor project progress · Jira MPMT-57

Review owner: Sanjay, Developer · v2.6 · 19 December 2026

All of this is in `portal/activities.py`. The flow is drawn in the [activity diagram](../Diagrams/Sprint-1-AD-PB-12-Activities-and-monitoring.png).

## 1. Who can start a collection

| Starter | How | Projects | Recorded as |
| --- | --- | --- | --- |
| Schedule | `collect_project_activities --scheduled` every 15 minutes | All | `scheduled` |
| Operator | `collect_project_activities`, optionally `--project PR001` | All or one | `command` |
| Manager | Collect activity button | Own open project | `manager`, with the user |

All three call `collect_activities`. Opening a page never does. The service refuses a manager collection unless the user is the active manager of that project, and then records nothing. An empty `--project` value is an error. A collection never adds tasks. They come from the task form or from Load Jira tasks of PB11.

## 2. Steps of one run

1. Read `pb12_data.json`. If the file is missing, not readable or has no list of environments, the run fails.
2. Open a transaction and take the write lock. Recheck manager access before saving.
3. Read all projects, employees, teams, environments and saved IDs once.
4. Check every record in the order of section 3.
5. Save each new activity and count every record in exactly one group.
6. Save the `CollectionRun` with its counts, then commit.

## 3. Order of the checks

The first reason that applies decides the group.

| Step | Commits and test runs (file_activity) | Group |
| ---: | --- | --- |
| 1 | Project ID does not exist | Unmatched |
| 2 | No environment with this project, type and exact name | Unmatched |
| 3 | Record or ID is missing, has a wrong type or holds unreadable text or a NUL character | Invalid |
| 4 | ID already saved for this environment | Already collected |
| 5 | Bad summary, time, task, test counts or missing employee. Also any other tool type | Invalid |
| 6 | Employee ID does not exist exactly like this, also with its spaces | Unmatched |
| 7 | Project is completed | Skipped |
| 8 | Employee is not on the team | Unmatched |
| 9 | Assignment is inactive | Skipped |
| 10 | Time is in the future | Skipped |

| Step | Meetings and Jira work (pb02_activity) | Group |
| ---: | --- | --- |
| 1 | Record is already linked | Already collected |
| 2 | Project ID is missing or does not exist | Unmatched |
| 3 | The project name is missing, unreadable or holds a NUL character | Invalid |
| 4 | The project name belongs to another project today | Unmatched |
| 5 | Project has no Calendar or Jira environment | Unmatched |
| 6 | Project is completed | Skipped |
| 7 | Employee is not on the team | Unmatched |
| 8 | Assignment is inactive | Skipped |
| 9 | Meeting not accepted, or Jira record without hours and activity | Skipped |
| 10 | Meeting has not ended, or the day is in the future | Skipped |
| 11 | The project name is longer than 100 characters | Invalid |

Steps 3 and 11 were added after finding R06. The link stores a copy of the project name, so a name that the database cannot store stopped the whole run before. Steps 9 and 10 are the same eligibility rules as `suggestions.py`. The test `test_same_eligibility_as_the_timesheet_suggestions` compares both results.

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
| Project renamed | No effect. The ID is used | No effect. The project ID in the PB02 record is used (D-10) |
| Another project takes the old name | No effect | Saved links stay with the first project. New records with the old name and the first project's ID are unmatched, because the two do not agree |
| PB02 record has no project ID | Not possible | Unmatched. `load_pb02_data` fills it for unedited sample records, if the project still has the name from the sample |
| Similar names, such as Portal and Portal 2 | No effect | Never match |
| Environment renamed | Refused once it has activity | Refused once it has activity |

**Why the name is not used.** The first version matched PB02 records by the current project name. The independent review renamed a project, gave its old name to another manager's project, and the old work appeared there (F01). A name can be used again. A project ID cannot change.

## 6. Collection and timesheet suggestions

PB02 and PB12 both read `CalendarMeeting` and `JiraTaskActivity`. Neither calls the other, and neither needs the other to run first. PB12 does not import any timesheet model. It therefore cannot confirm, change, submit or approve hours.

The same record can appear as a worklog on the progress page and as a suggestion in the timesheet. This is not double counting, because the progress page shows hours **logged in Jira** and the timesheet holds hours **the employee confirmed**. The two totals are never added together. They can also differ: when a Jira record is corrected after the employee confirmed it, the progress page shows the new value and the timesheet keeps the confirmed one.

## 7. What happens when a run fails

| Cause | Activity | Run history | User sees |
| --- | --- | --- | --- |
| File missing, damaged or without the expected structure | Unchanged | Failed, with reason | Reason in the message and on the page |
| Database busy | Unchanged | Failed, if the database becomes free in time. Otherwise the log | "The database was busy. Nothing was saved." |
| Unexpected error | Unchanged | Failed, with the error type | A safe warning. Technical details stay in the log |
| One bad record | Other records are saved | Successful, with the invalid count | The counts |
| The project was completed while the request waited | Unchanged | No row | "Completed projects are read-only." |
| The manager lost the project or the account was closed while the request waited | Unchanged | No row | Access denied |

If both writes are blocked, the log identifies the trigger, project scope, start time and reason. No later history row is promised. A successful run covers projects present when the lock was taken, including projects created while the sample file was read.

The command ends with an exit code other than 0 after a failed run, so Task Scheduler or cron can notice it.
