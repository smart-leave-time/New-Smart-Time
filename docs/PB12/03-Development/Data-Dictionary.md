# Data dictionary

PB12 · Collect work activities and monitor project progress · Jira MPMT-57

Review owner: Sanjay, Developer · v2.7 · 20 December 2026

## 1. portal_projectactivity

| Field | Type | Required | Meaning |
| --- | --- | --- | --- |
| `id` | Big integer | Yes | Primary key |
| `environment_id` | Foreign key | Yes | The `WorkEnvironment` it came from. It also gives the project |
| `employee_id` | Foreign key | Yes | The `EmployeeProfile` who did the work |
| `activity_type` | Text, 8 | Yes | `commit`, `jira`, `meeting` or `test_run` |
| `meeting_id` | One-to-one link | Meetings only | The PB02 `CalendarMeeting` |
| `jira_work_id` | One-to-one link | Jira work only | The PB02 `JiraTaskActivity` |
| `source_project_name` | Text, 100 | Meetings and Jira work | Project name in the PB02 record when it was linked. Set automatically. A record whose name is missing, unreadable or longer than 100 characters is not linked. Added by migration 0012 |
| `source_id` | Text, 64 | Commits and test runs | ID in the source, for example `9f2c41a` or `TR-101` |
| `summary` | Text, 200 | Commits and test runs | Commit message or test run name |
| `occurred_at` | Date and time | Commits and test runs | When it happened. Stored in UTC |
| `task_key` | Text, 64 | No | Jira task named in a commit. Information only |
| `tests_passed` | Whole number | Test runs only | 0 to 1,000,000 |
| `tests_failed` | Whole number | Test runs only | 0 to 1,000,000 |
| `collected_at` | Date and time | Yes | When the portal saved it. Set automatically |

## 2. portal_collectionrun

| Field | Type | Required | Meaning |
| --- | --- | --- | --- |
| `id` | Big integer | Yes | Primary key |
| `started_at`, `finished_at` | Date and time | Yes | Start and end in UTC |
| `trigger` | Text, 10 | Yes | `scheduled`, `manager` or `command` |
| `started_by_id` | Foreign key to User | Manager runs only | The manager who selected the button |
| `project_id` | Foreign key | Manager runs, or `--project` | Empty means all projects |
| `outcome` | Text, 8 | Yes | `success` or `failed` |
| `read_count` | Whole number | Yes | Sample records read |
| `new_count` | Whole number | Yes | Saved now |
| `duplicate_count` | Whole number | Yes | Already collected |
| `invalid_count` | Whole number | Yes | Unusable details |
| `unmatched_count` | Whole number | Yes | No certain project, environment or team member |
| `skipped_count` | Whole number | Yes | Left out by a business rule |
| `message` | Text, 200 | Failed runs only | Reason for the failure |

Since migration 0013 the database itself checks the lengths, whole numbers and times of both tables. A run count can be at most 1,000,000,000. Migration 0014 rejects embedded NULs, year zero, hour 24 and malformed fractions. Only linked PB02 rows can carry `source_project_name`. Since migration 0016 the ID of a saved meeting, Jira record or environment cannot change.

## 3. Existing tables that PB12 reads

| Table | Fields used | Used for |
| --- | --- | --- |
| `portal_calendarmeeting` | employee, meeting ID, date, start, end, title, project ID, project name, response | Meetings |
| `portal_jirataskactivity` | employee, task ID, date, title, project ID, project name, activity, logged hours | Jira work |
| `portal_project` | ID, name, manager, status, client, type, hours, dates | Matching and overview |
| `portal_workenvironment` | project, type, name | Matching |
| `portal_projectassignment` | project, employee, role, active | Matching and team |
| `portal_projecttask` | project, status | Completion |
| `portal_employeeprofile`, `portal_managerprofile`, `auth_user` | IDs and names | Matching, access and names |

Migration 0012 added the project ID to the two PB02 tables: `project_code`, text of 16, may be empty. PB02 itself does not use it.

PB12 never reads `portal_timesheet`, its entries, suggestions, submissions or manual entries.

## 4. Sample file portal/pb12_data.json

| Key | Type | Example | Rule |
| --- | --- | --- | --- |
| `environments` | List | | One group for each tool. At least one |
| `project` | Text | `PR001` | Must equal a project ID |
| `type` | Text | `github` or `tests` | Another type is invalid if that tool is connected to the project, otherwise unmatched |
| `name` | Text | `portal repository` | Must equal the environment name exactly |
| `activities` | List | | The records of this tool |
| `id` | Text | `9f2c41a` | Required, at most 64 characters |
| `employee` | Text | `E01` | Required. Must equal an employee ID exactly, also capitals and spaces |
| `time` | Text | `2026-12-07T15:40:00+05:30` | Required, with a real time zone |
| `summary` | Text | `Add sign-in form` | Required, at most 200 characters |
| `task` | Text | `JT01` | Optional. Commits only |
| `passed`, `failed` | Whole number | `44`, `4` | Required for test runs, 0 to 1,000,000 |

`portal/pb02_data.json` has one new key, `project_ids`. It gives the project ID for each project name of the PB02 sample. The loader uses an ID only if the project with this ID has the same name in the database.

## 5. Calculated values, never stored

| Value | Calculated from |
| --- | --- |
| Completion | Tasks with the status Done ÷ all tasks |
| Pass rate | Passed ÷ (passed + failed) |
| Hours logged in Jira | Sum of `logged_hours` above 0 in linked Jira work |
| Meetings | Different meeting ID and date pairs |
| Last successful collection | Latest successful run that covered the project |
