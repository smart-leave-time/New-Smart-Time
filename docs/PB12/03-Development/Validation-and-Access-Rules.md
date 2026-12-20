# Validation and access rules

PB12 · Collect work activities and monitor project progress · Jira MPMT-57

Review owner: Sanjay, Developer · v2.7 · 20 December 2026

This document shows where each rule is enforced. The rules themselves are in [Business rules](../01-Requirements/Business-Rules.md) and [Access rules](../01-Requirements/Access-Rules.md).

## 1. Validation of sample records

| Rule | Code | Result |
| --- | --- | --- |
| The file is valid JSON with a list of at least one environment | `read_sample_file` | The whole run fails. `{}`, `""`, `[]` and `null` are refused |
| ID and summary are readable text and not blank | `text` | Invalid. Half of a two-part character, such as `\ud800`, is refused |
| The employee ID is text and not empty | `file_activity` | Invalid. It is then compared exactly, so `" E01"` is unmatched |
| The task is text, empty or missing | `file_activity` | Invalid for `false`, `0` or a list |
| The time is real and has a real time zone | `event_time` | Invalid. `+05:90` is refused |
| Test counts are whole numbers from 0 to 1,000,000 | `test_count` | Invalid. `true`, `"12"`, `1.5` and 1,000,001 are refused |
| ID at most 64 and summary at most 200 characters | Model field, checked by `full_clean` | Invalid |
| The project name of a meeting or Jira record is readable text and not blank | `text` in `pb02_activity` | Invalid |
| The same name has at most 100 characters | Model field, checked by `full_clean` | Invalid |
| The file holds only commits and test runs | `file_activity` | Invalid, if that tool is connected. Otherwise the record is unmatched first |

## 2. Rules at three levels

| Rule | Service | Model clean | Database |
| --- | --- | --- | --- |
| Employee is active on the team | `check_team` | Yes | `pb12_activity_insert` |
| Project is open | `check_team` | Yes | `pb12_activity_insert`, `pb12_activity_delete` |
| Activity type fits the environment | `file_activity`, `pb02_activity` | Yes | `pb12_activity_insert` |
| PB02 record belongs to the employee | By design | Yes | `pb12_activity_insert` |
| PB02 record belongs to the project | `pb02_activity` | Yes | `pb12_activity_source` |
| Each activity once | `saved`, `project_activity` | Yes | Unique constraint and one-to-one links |
| Saved activity never changes | Never updates | Yes | `pb12_activity_update` |
| Environment keeps its identity | Not needed | `WorkEnvironment.clean` | `pb12_environment_update`, `pb12_workenvironment_id` |
| Run counts add up | Counts each record once | Yes | `run_counts_add_up` |
| Text length, whole numbers and valid times of activity | `text`, `test_count`, `event_time` | Yes | `pb12_activity_values` |
| The same for a collection run | By design | Yes | `pb12_run_insert`, `pb12_run_update` |

Model validation gives early feedback. SQLite also checks direct writes. Migration 0014 refuses `INSERT OR REPLACE` on saved activity, runs and linked records, and the unusual values of N02. Migration 0016 refuses a new ID for a meeting, Jira record or environment (R04). The setting `PRAGMA recursive_triggers` in `config/settings.py` makes every delete rule count for `REPLACE` too (R05). The [Database design](../02-Design/Database-Design.md), section 3, explains both.

One difference is known: if Python code gives the model 1.5 tests, Django saves 1. The collection refuses 1.5 before that, and the database refuses it in direct SQL. The limit of 1,000,000 was chosen by the developer's side, because SQLite could not add up unlimited numbers (F10). The BA can change it.

## 3. Access checks for each request

| Order | Check | Code | Refused with |
| ---: | --- | --- | --- |
| 1 | Valid CSRF token, for POST | Django middleware, before the view | 403 |
| 2 | Signed in | `role_required("manager")` | Redirect to sign-in |
| 3 | Account is a manager | `role_required("manager")` | 403 |
| 4 | Correct method | `require_safe` or `require_POST` | 405 |
| 5 | Project belongs to this manager | `managed_project` | 403, the same page as for an unknown ID |
| 6 | Project is open, for collecting | `project_collect` | "Completed projects are read-only." |
| 7 | User is the active manager of the project | `check_manager` in the service | Error before anything is recorded |
| 8 | After waiting for the write lock: the same user is still the manager and the project is still open | `collect_activities`, then `project_collect` | "Completed projects are read-only." for the project's own manager, otherwise 403. Nothing is recorded |

`role_required` also tells the browser not to store the page.

## 4. How timesheet privacy is enforced

1. `activities.py` and `progress.py` import no timesheet model.
2. The page receives the project, the workspace identity and the values of `progress_figures`.
3. The test `test_page_reads_no_timesheet_table` records every query of the page and refuses any timesheet table name.
4. The test `test_draft_changes_do_not_change_the_page` adds a manual draft entry, then checks that the page is identical. Confirming hours is covered by `test_complete_scenario`.

## 5. Safe output

Commit messages, meeting titles and test names come from outside the portal. Django templates escape them, so a message such as `<script>` is shown as text. The test `test_source_text_is_escaped` checks this. Error messages never show file paths, stack traces or record details.
